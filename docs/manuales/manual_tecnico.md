# Manual técnico · SGR La Serena

Para quien mantiene o extiende el sistema. La instalación está en [`../instalacion.md`](../instalacion.md); el modelo de datos en [`../bd/modelo_de_datos.md`](../bd/modelo_de_datos.md); la seguridad en [`../seguridad/owasp_top10.md`](../seguridad/owasp_top10.md).

---

## 1. Arquitectura

```mermaid
flowchart LR
    N[Navegador<br/>HTML + sgr.js + SweetAlert2] -->|HTTPS 443| X[Nginx<br/>TLS Let's Encrypt · estáticos y proxy]
    APP[App móvil Android<br/>React Native · Expo] -->|HTTPS 443 · token| X
    LE[Let's Encrypt] -.->|certificado de 6 días<br/>renovación automática| X
    X --> G[Gunicorn<br/>3 procesos]
    G --> D[Django 5.2]
    D --> M[(MySQL 8)]
    D --> A[/Archivos<br/>/opt/sgr/archivos/]
    D --> C[/Caché<br/>/opt/sgr/cache/]
    D -.->|SMTP| S[Correo]
```

- **Monolito Django** con plantillas del servidor y sin framework de JavaScript. El JavaScript (`static/js/sgr.js`) solo mejora la experiencia (validación previa, confirmaciones, lista dependiente, medidores, TUBO arrastrable) y el sistema funciona igual si falla.
- **API REST para la app móvil (EV4)** en la app `api` (`/api/v1/`): JSON con autenticación por token. No usa la sesión de la web y aplica las mismas reglas que las pantallas, porque ambas llaman a `gestion/servicios.py`.
- **HTTPS en la instancia (EV4)**: Nginx atiende TLS 1.2/1.3 con un certificado gratuito de Let's Encrypt emitido para la IP elástica (el Learner Lab no tiene dominio y no permite crear distribuciones de CloudFront). HTTP redirige a HTTPS; Django recibe el protocolo en `X-Forwarded-Proto` y marca las cookies `Secure` y envía HSTS. El certificado dura 6 días y se renueva solo (`sgr-certificado.timer`).
- **Sin dependencias en CDN**: Bootstrap Icons y SweetAlert2 están en `static/vendor/`, lo que permite una CSP `'self'`.
- **Configuración por variables de entorno** (`.env`), nunca en el código.

### Pila

| Capa | Tecnología | Versión |
|---|---|---|
| Lenguaje | Python | 3.11 – 3.13 |
| Framework | Django | 5.2 LTS |
| Base de datos | MySQL (producción) · SQLite (desarrollo y pruebas) | 8.0 · 3 |
| Servidor de aplicación | Gunicorn | 23+ |
| Proxy y estáticos | Nginx · WhiteNoise | — |
| Excel | openpyxl | 3.1 |
| Pruebas | unittest de Django · Playwright · Locust | — |

---

## 2. Estructura del código

```
sgr/            settings.py (todo por variables de entorno), urls.py, wsgi.py
core/           motor CRUD (crud.py), auditoría (models.py), seguridad (seguridad.py),
                exportación Excel (excel.py), etiquetas de plantilla (templatetags/sgr_tags.py)
cuentas/        Usuario, Rol, Permiso, acceso y recuperación, middleware de delegación activa,
                permisos (permisos.py), módulos del menú (modulos.py), datos iniciales (inicial.py)
catalogos/      Delegación, Sector del territorio, Ítem de medición, Cargo, Tipo y Sub atención (mantenedores)
atenciones/     Atención a vecinos por RUT (EV1), con estado y seguimiento (SeguimientoAtencion)
gestion/        Matriz SGR: modelos, reglas.py, calculos.py, forms.py, views.py,
                importacion.py (base JJVV), inicial.py (períodos, metas y demostración)
cartas/         TUBO de cartas (hoja «TUBO CARTAS»): Carta, HistorialCarta, vistas, formularios y demostración
api/            API de la app móvil (EV4): TokenApp (models.py), autenticacion.py, serializacion.py, views.py, urls.py
gestion/servicios.py   reglas compartidas por la web y la API: mover en el TUBO, adjuntar evidencia, aprobar o rechazar
templates/      layouts/, parciales/, una carpeta por app
static/         css/sgr.css, js/sgr.js, vendor/, img/
pruebas/        pruebas funcionales (307)            pruebas_ui/  navegador real (27)
pruebas_estres/ Locust y monitor de recursos       scripts/     matriz de pruebas, EXPLAIN, SQL
deploy/         instalar_ec2.sh, actualizar.sh, sgr.service, nginx-sgr.conf,
                configurar_https.sh, nginx-sgr-https.conf (EV4, HTTPS con Let's Encrypt),
                crear_cloudfront.sh, configurar_cloudfront.sh, nginx-sgr-cloudfront.conf (alternativa con CloudFront)
docs/           bd/, seguridad/, pruebas/, manuales/, movil/ (notas de la app), entrega_final/ (EV4)
```

---

## 3. Cómo viaja una petición

1. `SecurityMiddleware` y `SeguridadMiddleware` (`core/seguridad.py`): cabeceras y límite por IP en acceso y recuperación.
2. `AuthenticationMiddleware`: identifica al usuario.
3. `ContextoDelegacionMiddleware` (`cuentas/middleware.py`): calcula `request.delegaciones_autorizadas` y `request.delegacion_activa`, validando en cada petición que la delegación guardada en la sesión siga autorizada.
4. La vista se protege con `@permiso_requerido('modulo', 'accion')` (`cuentas/permisos.py`). Si falta el permiso, `denegar()` responde 403 y lo registra en la auditoría.
5. Dentro de la vista, **acceso por objeto**: `actividades_visibles(request)` filtra por delegación activa y, si el usuario no ve al equipo, por funcionario; `obtener_actividad(request, pk)` devuelve `None` si la actividad está fuera de su alcance.
6. Las operaciones que cambian datos llaman a `registrar(request, evento, entidad, …)` (`core/models.py`).

### Permisos

Un **permiso** es un par `modulo.accion` (`ver`, `crear`, `editar`, `eliminar`, `exportar`). Los **roles** agrupan permisos y tienen **alcance** global (todas las delegaciones) o por delegación (solo las asignadas al usuario). Los módulos y su grupo en el menú están en `cuentas/modulos.py`; los roles iniciales en `cuentas/inicial.py` (`ROLES`).

### Correcciones de la revisión EV2 (`ev2-2.1.0`)

| Corrección | Dónde | Detalle |
|---|---|---|
| Comuna con selector | `catalogos/models.py` (`COMUNAS`), migración `catalogos/0003` | `Delegacion.comuna` usa las 15 comunas de la Región de Coquimbo como opciones y `La Serena` por defecto. La migración normaliza valores escritos a mano («la serena» → «La Serena») |
| Seguimiento de atenciones | `atenciones/models.py`, `views.seguimiento`, migración `atenciones/0002` | `Atencion.estado` (ABIERTA/CERRADA), `cerrada`, `cerrada_por` y la tabla `SeguimientoAtencion` (NOTA, CIERRE, REAPERTURA, con comentario obligatorio). La vista bloquea la fila (`select_for_update`), verifica la delegación autorizada y audita (`MODIFICACION` o `CAMBIO_ESTADO`). Nuevo permiso `atenciones.editar` para delegado y funcionario |
| Contraseñas privadas | `cuentas/forms.py` (`UsuarioForm`), `cuentas/correo.py` | El formulario de usuarios no tiene campos de contraseña: la cuenta nueva queda sin clave utilizable y recibe el enlace de bienvenida. Con `SGR_BANDEJA_REENVIAR_SMTP=1`, la bandeja de correos guarda y muestra los correos sin códigos de 6 dígitos ni enlaces `/bienvenida/` |
| Cargo en el formulario de usuario | `templates/cuentas/usuario_formulario.html` | El campo `cargo` no se dibujaba y guardar una edición lo dejaba vacío; ahora se muestra y se conserva |

### Observaciones de la revisión EV2 (`ev2-2.2.0`)

| Observación | Dónde | Detalle |
|---|---|---|
| Períodos más claros y detallados | `gestion/views.py` (`periodos`, `periodo_ver`, `parametros_periodo`), `Periodo.dias_transcurridos`, `dias_restantes`, `avance_tiempo`, `fase`; plantillas `periodos.html` y `periodo_ver.html` | Período en curso con línea de tiempo y resumen; parámetros como tarjetas; tarjetas de todos los períodos. Nueva ruta `periodos/<pk>/` con actividades por estado y por mes (`TruncMonth`), resultado por delegación con `calculos.indicadores` y `resultado_equipo`, y metas por cargo. Alcance: un perfil por delegación solo ve sus delegaciones. Abrir o cerrar desde el detalle vuelve al detalle (`volver=detalle`) |
| Tabla con filtros en Compromisos | `views._filtrar_compromisos`, `views.agenda`, `views.agenda_exportar` (ruta `agenda/exportar/`), `agenda.html` | Filtros por texto/folio, período, estado, plazo (vencidas, 7 días, al día, realizadas), sector, responsable (solo quien ve al equipo) y rango de fechas. Orden por urgencia con `Case/When`. Vista `tabla` (por defecto, paginada) o `tablero`. El Excel usa el mismo filtro y queda auditado (`EXPORTACION`, entidad `agenda`) |
| Hasta 3 encargados municipales | Modelo `EncargadoOrganizacion` (migración `gestion/0003`, que reemplaza la directiva de la `0002`), `OrganizacionForm`, plantillas `organizacion_formulario.html` y `organizacion_detalle.html`, `UsuarioForm._quitar_encargos_fuera_de_sus_delegaciones` | Organización × funcionario con puesto 1 a 3: `CHECK` de 1 a 3 y `UNIQUE (organizacion, orden)` y `(organizacion, usuario)`. El formulario ofrece 3 listas con funcionarios activos con cargo; `SelectConPadre` marca cada opción con las delegaciones del funcionario (varias, separadas por espacio) y `sgr.js` las filtra según la delegación elegida. El servidor valida delegación y repetidos, y al guardar deja los puestos correlativos. Listado y Excel con `prefetch_related('encargos__usuario')`; filtro `?a_cargo=mias`; la ficha de usuario lista «Organizaciones a cargo» |
| Sector dentro del territorio | Modelo `Sector` (migración `catalogos/0004`), mantenedor `Sectores` (módulo `sectores`), `Organizacion.sector` y `Actividad.sector` | Catálogo por delegación con código `SEC###` y nombre único por delegación. En organizaciones, la lista de sectores se filtra en el navegador según la delegación (`SelectConPadre` agrega `data-padre`; `sgr.js` oculta las demás) y el servidor rechaza un sector ajeno. En actividades se ofrecen los de la delegación activa; si no se elige y la organización tiene sector, se hereda. `Actividad.territorio` pasa a ser la «referencia del lugar». Sectores iniciales en `cuentas/inicial.py` (`SECTORES`) |
| Importación con sector | `gestion/importacion.py` | «ALFALFARES» se importa como sector Alfalfares de La Antena (antes: Rural inferido) y el sector se deduce del nombre cuando coincide con uno de la delegación |
| Ficha con fechas (error) | `core/templatetags/sgr_tags.py` (`fecha_ficha`), `templates/crud/detalle.html` | La ficha común formateaba toda fecha con hora y fallaba (500) en organizaciones con fecha de constitución |

Permisos nuevos: `sectores.*` (coordinador: todos; delegado: ver, crear y editar en sus delegaciones; consultor: ver). `sgr_inicializar` los aplica al actualizar.

### Correcciones de la evaluación de la unidad 3 (`ev3-3.0.0`)

| Corrección | Dónde | Detalle |
|---|---|---|
| TUBO de cartas | App `cartas` (migración `cartas/0001`): `Carta`, `HistorialCarta`, `views.py`, `forms.py`, `inicial.py`; plantillas `templates/cartas/`; módulo `cartas` en `cuentas/modulos.py` | Cada fila de la hoja «TUBO CARTAS» es una `Carta` de la delegación activa: fecha, N.º de Oficina de Partes, `para` (Alcaldesa, Delegado, Otro), remitente (y organización opcional), contacto (teléfono normalizado o correo), tema, fecha de la actividad (y término), encargado (funcionario de la delegación), estado (`EN_PROCESO`, `APROBADA`, `FINALIZADA`, `NO_APLICA`), pronunciamiento (Gabinete, Delegado, Alcaldesa, No aplica), derivada a y observación. `fecha_cierre` se fija al pasar a un estado cerrado y se borra al reabrir. `resumen()` replica la hoja: cantidad por estado y porcentajes sobre las que aplican (sin «No aplica»). `vencida`: en proceso con la fecha de la actividad ya pasada. Rutas `cartas/`, `cartas/nueva/`, `cartas/<pk>/` (ver, `editar/`, `estado/`, `mover/` con JSON, `eliminar/`) y `cartas/exportar/`. Índices `(delegacion, -fecha, -id)` y `(delegacion, estado, fecha_actividad)` |
| Tarjeta vencida en el TUBO | `Actividad.plazo`, `views.agenda` y `actividad_mover` (devuelve `plazo`), `agenda.html`, `sgr.css` | Tarjeta de resumen «Vencidas» (enlace a `?plazo=vencidas`) y marca en cada tarjeta: «Vencida · N días de atraso» (rojo), «Vence hoy» y «Vence en N días» (ámbar, hasta 7 días). La regla CSS de la tarjeta vencida tiene más especificidad que el color de la columna, que antes la ocultaba. En la tabla, la fecha de compromiso vencida lleva el mismo relleno rojo de la hoja TUBO (`#F4C7C3`) |
| Tablero arrastrable común | `static/js/sgr.js` (bloque «TUBO en tarjetas») | El mismo código sirve a los dos TUBOs. Cada tablero declara en el HTML los estados que cierran (`data-cierres`), las columnas que piden confirmación (`data-confirmar…`) y su resumen: `data-suma="A B"` (cantidad), `data-tasa="A B|C D"` (porcentaje, con `data-verde`/`data-ambar` para el color) y `data-vencidas`. El servidor responde `vencida` y `plazo` y la tarjeta se repinta con eso |
| Paginador 10/20/50/100 | `core/paginacion.py` (`paginar`, `OPCIONES_POR_PAGINA`), `templates/parciales/_paginador.html` | Todas las vistas con listado usan `paginar(request, consulta)`. `?por_pagina=` solo acepta 10, 20, 50 o 100; otro valor vuelve al predeterminado. El selector conserva los demás parámetros como campos ocultos y se envía al cambiar |
| Búsqueda automática en Compromisos | `agenda.html` (`data-busqueda-viva`) | Igual que en los demás listados: filtra 550 ms después de dejar de escribir |
| Columna «Vencido» (`ev3-3.1.0`) | `Actividad.VENCIDO` (migración `gestion/0005`), `Actividad.filtro_vencidas()`, `Actividad.error_al_pasar_a()`, `actividad_mover`, `EstadoActividadForm`, `agenda.html`, `sgr.js`, `inicial._demo_columna_vencido` | Quinto estado del TUBO, entre En proceso y Realizado. Solo pasa a `VENCIDO` una solicitud con la fecha de compromiso ya pasada: lo valida el servidor (JSON 400 en el TUBO, error en la ficha) y en la página la columna lleva `data-solo-vencidas` (no recibe la tarjeta y su opción del menú queda deshabilitada). `ActividadForm` no ofrece el estado al crear. `vencida` y `filtro_vencidas()` cuentan las que están en la columna y las vencidas por fecha en otra columna; esa misma Q se usa en el resumen, el filtro `plazo=vencidas`, el tablero y los períodos. «Vencido» no cierra la solicitud (no fija `fecha_cierre`) y cuenta como no resuelta en la tasa. Con `--demo`, si la columna está vacía, la mitad de las vencidas parte en ella |
| Columna «Vencida» en el TUBO de cartas (`ev3-3.2.0`) | `Carta.VENCIDA` (migración `cartas/0002`), `Carta.ABIERTOS`, `Carta.filtro_vencidas()`, `Carta.error_al_pasar_a()`, `carta_mover`, `CartaForm`, `EstadoCartaForm`, `templates/cartas/tubo.html`, `inicial._demo_columna_vencida` | Mismo criterio que en Compromisos: solo pasa a `VENCIDA` una carta con la fecha de actividad ya pasada (servidor, columna con `data-solo-vencidas` y opción deshabilitada); no se ofrece al registrar y, al editar, una carta «Vencida» no puede quedar con la actividad en el futuro. No es un estado cerrado (no fija `fecha_cierre`) y cuenta entre las que aplican, como pendiente. En tableros de 5 columnas la marca de plazo se parte en dos líneas en vez de ensanchar la tarjeta |

Permisos nuevos: `cartas.*` (delegado: todos; funcionario: ver, crear y editar; coordinador y consultor: ver). `sgr_inicializar` los aplica al actualizar; con `--demo` crea cartas ficticias si no hay ninguna.

### Entrega final EV4 (`ev4-4.0.0`)

| Cambio | Dónde | Detalle |
|---|---|---|
| Reglas compartidas web y API | `gestion/servicios.py` | `ve_equipo`, `puede_mover`, `puede_subir_evidencia`, `puede_validar` (nadie valida lo propio), `cambiar_estado`, `adjuntar_evidencia` y `decidir_validacion`. Las vistas web (`gestion/views.py`) y la API los usan, así una regla no puede quedar distinta en un camino |
| Aprobación por la coordinación | `cuentas/inicial.py` (Coordinador con `validacion.editar`), `gestion/views.py` (`validacion`, `validar`, `evidencia_ver`), `templates/gestion/validacion.html`, `actividad_ver.html` | La bandeja ordena primero las actividades con evidencia y muestra hasta 3 miniaturas por fila; `evidencias/<pk>/ver/` entrega JPG/PNG para verse en el navegador (con el mismo control de alcance que la descarga) y manda a descargar los PDF. La coordinación no mueve tarjetas: la ficha le ofrece aprobar, no cambiar el estado |
| Corrección tras un rechazo | `adjuntar_evidencia` | Una evidencia nueva sobre una actividad rechazada la devuelve a «Por validar» (borra quién y cuándo, conserva el motivo) y lo registra en la auditoría; la ficha y la bandeja muestran «Corregida tras un rechazo · se pidió: …». En un período cerrado ya no se adjuntan evidencias (antes solo se ocultaba el formulario) |
| API de la app | `api/` (migración `api/0001`) | Ver la tabla de la sección 3.1 |
| HTTPS con Let's Encrypt | `deploy/configurar_https.sh` (instancia), `deploy/nginx-sgr-https.conf`, `sgr-certificado.timer` | Certbot 5.4+ en `/opt/certbot` pide el certificado para la IP elástica (perfil «shortlived», 6 días) validando por el puerto 80; Nginx sirve TLS 1.2/1.3 y redirige HTTP a HTTPS (salvo `/salud/` y la validación); el temporizador revisa al encender y cada 4 horas y recarga Nginx con cada certificado nuevo; `SGR_HTTPS=1` activa cookies `Secure`, redirección y HSTS. Alternativa para una cuenta AWS normal: `crear_cloudfront.sh` y `configurar_cloudfront.sh` con `SGR_CLOUDFRONT=1` (en el Learner Lab, `CreateDistribution` responde AccessDenied) |
| Contraseña de demostración fuera del repositorio | `SGR_CLAVE_DEMO`, `SGR_CLAVE_DEMO_VISIBLE`, `sgr_inicializar --renovar-claves-demo`, `core/context_processors.py`, `cuentas/acceso.html` | En AWS la contraseña de las cuentas de evaluación se define en el `.env`; la pantalla de acceso puede mostrar los usuarios sin la contraseña; el comando la renueva en las cuentas existentes y cierra sus sesiones de app |
| Evidencias de demostración | `gestion/demo_evidencias/*.jpg`, `scripts/generar_fotos_demo.py`, `inicial._demo_evidencias` | 4 ilustraciones sintéticas (marcadas como tales) asociadas a compromisos realizados de la Delegación Rural, por aprobar; solo se cargan si no existen |
| Verificación del despliegue | `scripts/verificar_despliegue.py` | Controles de funcionamiento y OWASP contra la URL publicada, solo con la biblioteca estándar |

### 3.1 API de la app móvil

Referencia completa con ejemplos: [`../movil/notas_app_movil.md`](../movil/notas_app_movil.md).

| Método y ruta (`/api/v1/…`) | Permiso | Qué hace |
|---|---|---|
| `GET /` | — | Prueba de conexión (versión) |
| `POST /sesion/` · `DELETE /sesion/` | — | Inicia sesión (usa `AccesoForm`: bloqueo, mensaje genérico, auditoría; cuenta en el límite por IP) · cierra la sesión del dispositivo |
| `GET /yo/` | sesión | Perfil, delegaciones y qué puede hacer |
| `GET /resumen/` | `agenda.ver` | Conteos del período para la pantalla de inicio |
| `GET /compromisos/` · `GET /compromisos/{id}/` | `agenda.ver` | Lista paginada con filtros · ficha con evidencias, historial y permisos |
| `POST /compromisos/{id}/evidencias/` | `evidencias.crear` | Sube la foto (multipart; `EvidenciaForm` y `adjuntar_evidencia`) |
| `POST /compromisos/{id}/estado/` | `actividades.crear` | Mueve en el TUBO (`cambiar_estado`, `error_al_pasar_a`) |
| `GET /aprobaciones/` | `validacion.editar` | Bandeja por aprobar (por defecto solo con evidencia, sin los propios) |
| `POST /compromisos/{id}/aprobacion/` | `validacion.editar` | Aprueba o rechaza con motivo (`ValidacionForm`, `decidir_validacion`) |
| `GET /evidencias/{id}/archivo` | `evidencias.ver` | La foto, con el mismo alcance |

- **Token:** `TokenApp.emitir()` crea `sgr_` + 43 caracteres aleatorios (`secrets.token_urlsafe(32)`) y guarda solo su SHA-256 (`huella`, única). `TokenApp.vigente()` exige que no esté vencido (`SGR_API_TOKEN_HORAS`, 168 por defecto) ni cerrado y que la cuenta y su rol sigan activos. Máximo 5 sesiones abiertas por cuenta; cambiar la contraseña (recuperación o bienvenida) cierra todas.
- **Puerta de entrada:** el decorador `api()` (`api/autenticacion.py`) responde las peticiones previas CORS, valida el método (405 con `Allow`), el token (401) y el permiso (403, con auditoría), arma `request.user` y `request.delegaciones_autorizadas` y exime de CSRF (no hay cookies en juego). Todas las respuestas llevan `Cache-Control: no-store` y CORS abierto solo en `/api/`.
- **Alcance:** `_compromisos_visibles` = actividades con fecha de compromiso de las delegaciones autorizadas; el funcionario solo las suyas. Fuera de alcance responde 404 y queda en la auditoría.
- **Datos personales:** los JSON no incluyen nombre ni teléfono del vecino (`api/serializacion.py`).

---

## 4. La matriz SGR

### 4.1 Dónde vive cada regla

| Regla | Código | Cómo |
|---|---|---|
| 1 · Delegado solicitante sin puntaje | `reglas.evaluar_puntaje` | `puntua=False` con motivo |
| 2 · Nombre y teléfono | `reglas.evaluar_puntaje`, `reglas.normalizar_telefono`, `ActividadForm` | Teléfono inválido se rechaza; faltante deja sin puntaje |
| 3 · Máximo 7 por día | `reglas.validar_cupo_diario` en `views.actividad_nueva` | Dentro de `transaction.atomic()` con `select_for_update()` sobre el usuario, para que dos envíos simultáneos no pasen ambos |
| 4 · Cierre semanal | `reglas.validar_fecha_actividad`, `fecha_minima_de_ingreso` | Se valida en el formulario y de nuevo dentro de la transacción |
| 5 · Gestión previa sin puntaje | `reglas.evaluar_puntaje` | `naturaleza=GESTION` |
| 6 · Alertas | `calculos.alertas_de_registro` | Tope diario, texto repetido, ingreso tardío, muchas sin puntaje |
| 7 · Tope 120 % | `calculos.indicadores` | `min(bruto, periodo.tope_item)` |
| 8 · Felicitaciones | `ObservacionForm`, `views.observaciones` | Respaldo obligatorio; permiso `observaciones.crear` solo para delegados; nadie se registra a sí mismo |
| 9 · Ausencias | `AusenciaForm`, `calculos.dias_ausencia` | Permiso `ausencias.crear` solo para delegados; sin superposición; días recortados al período |
| 10 · Equipo | `calculos.resultado_equipo` | Promedio de quienes tienen metas |

`puntua` y `motivo_sin_puntaje` se calculan al registrar la actividad (`views.actividad_nueva` → `reglas.aplicar_reglas_de_puntaje`); los campos que los determinan (naturaleza, solicitante, teléfono) no se editan después. Así las sumas son un `COUNT` sobre índice.

### 4.2 Cálculo

`gestion/calculos.py` reproduce las fórmulas del Excel en un solo lugar (ver el encabezado del archivo). `indicadores(periodo, funcionarios)` hace **6 consultas agregadas** sin importar cuántas actividades haya:

1. Metas de los cargos involucrados
2. Avance por funcionario e ítem (`COUNT` agrupado)
3. Proporción TUBO por funcionario
4. Ausencias
5. Felicitaciones y reclamos
6. (en el tablero) contadores de la delegación

Los parámetros (topes, bono, descuento, umbrales) son columnas de `Periodo`, así un cambio de política no exige tocar código.

### 4.3 Fecha de trabajo

Todo lo que depende del día usa `reglas.hoy()`, que devuelve `settings.SGR_FECHA_HOY` si está definida. Las pruebas fijan el miércoles 04-11-2026 para que los bordes de semana sean reproducibles.

### 4.4 Evidencias

`gestion/forms.validar_archivo`:

1. Comprueba la extensión contra `SGR_EVIDENCIA_FORMATOS`.
2. Lee los primeros bytes y compara con la firma del formato (`%PDF`, `\x89PNG`, `\xFF\xD8\xFF`).
3. Rechaza archivos sobre `SGR_EVIDENCIA_MAX_MB`.

El archivo se guarda como `evidencia/<uuid>.<ext>` (o `observacion/…` para los respaldos de felicitaciones) bajo `SGR_ARCHIVOS_DIR`, que **no** se publica por Nginx. La descarga pasa por `views.evidencia_descargar`, que valida el alcance antes de entregar un `FileResponse`.

### 4.5 Importación de la base JJVV

`gestion/importacion.py` lee el Excel por nombre de columna (tolerante a espacios), normaliza el nombre, traduce el territorio a la delegación, asigna la subfamilia por palabras clave, omite registros repetidos por número de personalidad jurídica y anota en `observacion` todo dato dudoso (socios no numéricos, fechas en texto, inscripción anterior a la constitución, territorio inferido). No pisa organizaciones marcadas como verificadas.

---

## 5. Comandos de administración

| Comando | Para qué |
|---|---|
| `python manage.py sgr_inicializar [--demo] [--clave X]` | Permisos, roles, catálogos, cargos, ítems, período vigente y metas. Con `--demo`, cuentas y datos ficticios. Idempotente |
| `python manage.py sgr_importar_organizaciones archivo.xlsx [--simular]` | Importa la base de organizaciones |
| `python manage.py sgr_probar_correo correo@dominio` | Envía un correo de prueba con la configuración SMTP |
| `python scripts/generar_matriz_pruebas.py [--ui]` | Ejecuta las pruebas y regenera `docs/pruebas/matriz_pruebas_sgr_ev2.xlsx` |
| `SGR_DB_MOTOR=mysql python scripts/medir_consultas.py` | `EXPLAIN ANALYZE` de las consultas críticas con volumen sintético |

---

## 6. Configuración

Todas las variables están comentadas en [`.env.example`](../../.env.example). Las específicas de esta versión:

| Variable | Defecto | Uso |
|---|---|---|
| `SGR_ARCHIVOS_DIR` | `archivos/` | Evidencias y respaldos (en AWS, `/opt/sgr/archivos`) |
| `SGR_EVIDENCIA_MAX_MB` | 2 | Tamaño máximo por archivo |
| `SGR_CACHE_DIR` | `cache/` | Caché en archivos compartida por los procesos de Gunicorn (en desarrollo se usa memoria) |
| `SGR_IP_MAX_INTENTOS` / `SGR_IP_VENTANA_MIN` | 20 / 15 | Límite por IP en acceso y recuperación |
| `SGR_DETRAS_DE_PROXY` | `1` si `DEBUG=0` | Toma la IP de la última entrada de `X-Forwarded-For` |
| `SGR_FECHA_HOY` | vacía | Fija la fecha del sistema (pruebas y demostraciones) |

---

## 7. Cómo extender

### Agregar un ítem a la matriz

1. **Configuración → Ítems de medición → Nuevo** (o agréguelo a `ITEMS` en `cuentas/inicial.py` para que lo cargue `sgr_inicializar`). Elija medición **Conteo** o **TUBO**.
2. **Metas y ponderaciones**: asígnelo a los cargos que correspondan, cuidando que los ponderadores sumen 100 %.

No hay que tocar código: el cálculo recorre las metas del cargo.

### Agregar un mantenedor (CRUD)

1. Modelo en la app que corresponda y migración.
2. En `mantenedores.py` de la app, una subclase de `core.crud.Mantenedor` con `modulo`, `modelo`, `formulario`, `titulo`, `columnas`, `busqueda`, `exportar` y `detalle`.
3. Agregar `*MI_MANTENEDOR.urls('codigo')` en `urls.py`.
4. Registrar el módulo en `cuentas/modulos.py` y en `MANTENEDORES`, y los permisos en los roles de `cuentas/inicial.py`.

Obtiene listado, búsqueda, paginación, ver, crear, editar, activar/desactivar, eliminar con protección de relaciones, exportación a Excel y auditoría.

### Agregar una regla de puntaje

Agregue la condición en `reglas.evaluar_puntaje` (devuelve `(puntua, motivo)`) y una prueba en `pruebas/test_matriz.py`. Para recalcular las actividades ya registradas:

```python
from gestion.models import Actividad
from gestion.reglas import aplicar_reglas_de_puntaje
for a in Actividad.objects.all():
    aplicar_reglas_de_puntaje(a); a.save(update_fields=['puntua', 'motivo_sin_puntaje'])
```

---

## 8. Pruebas

```bash
python manage.py test pruebas          # 307 pruebas funcionales (≈ 60 s en SQLite, ≈ 130 s en MySQL)
python manage.py test pruebas_ui       # 27 pruebas en Chromium con capturas en docs/pruebas/evidencias/
```

Cada prueba lleva un identificador en la primera línea de su docstring (`RG-07 · …`) que la matriz de pruebas cruza con los casos funcionales. El plan completo está en [`../pruebas/plan_de_pruebas_ev2.md`](../pruebas/plan_de_pruebas_ev2.md).

---

## 9. Operación

| Tarea | Comando |
|---|---|
| Estado del servicio | `systemctl status sgr nginx mysql` |
| Registro de errores | `journalctl -u sgr -n 100` |
| Respaldo de la base | `mysqldump --single-transaction sgr_laserena > respaldo_$(date +%F).sql` |
| Respaldo de evidencias | `tar czf evidencias_$(date +%F).tgz -C /opt/sgr archivos` |
| Publicar versión nueva | `sudo bash /opt/sgr/app/deploy/actualizar.sh` |
| Salud | `curl http://127.0.0.1:8000/salud/` |
| Verificar lo publicado (desde cualquier equipo) | `python scripts/verificar_despliegue.py https://3.211.71.204` |
| Estado del certificado HTTPS | `sudo /opt/certbot/bin/certbot certificates` · `systemctl list-timers sgr-certificado.timer` |
| Probar la renovación | `sudo /opt/certbot/bin/certbot renew --dry-run` |
| Sesiones abiertas de la app de una cuenta | `sudo -u sgr /opt/sgr/venv/bin/python manage.py shell -c "from api.models import TokenApp; print(TokenApp.objects.filter(usuario__nombre_usuario='bcastillo', revocado__isnull=True).count())"` |
