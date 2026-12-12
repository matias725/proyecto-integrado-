# Guía para la defensa · EV4 (entrega final)

Preguntas probables de la comisión, la respuesta corta y **qué mostrar** en pantalla para respaldarla. Ordenadas según los criterios de la rúbrica.

**Antes de empezar**

- Iniciar el Learner Lab (botón «Start Lab») unos 15 minutos antes: la instancia arranca sola y conserva la IP elástica.
- Abrir **https://3.211.71.204** (http://3.211.71.204 redirige a ella) con tres pestañas: `bcastillo` (funcionario), `arojas` (delegada, en DEL06 Rural) y `emunoz` (coordinadora, con la Delegación Rural elegida). La contraseña de las cuentas la tiene el equipo: **no se escribe en el informe ni en las diapositivas**.
- App móvil instalada en el teléfono (APK) con la sesión de `bcastillo` iniciada; la de `emunoz` en otro teléfono o en la web.
- Ejecutar `python scripts/verificar_despliegue.py https://3.211.71.204`: todo en «OK» antes de entrar a la sala.
- Tener abiertos: el Excel trimestral original, `docs/pruebas/matriz_pruebas_sgr_ev2.xlsx` y `docs/bd/modelo_de_datos.md`.
- Terminal lista con `python manage.py test pruebas.test_matriz` (tarda ≈ 4 s).

---

## 1. Interfaces y procesos

**¿Las interfaces cubren todos los procesos del requerimiento?**
Sí. Cada hoja del Excel y cada regla tiene su pantalla: registrar actividad (reglas 1-5), tablero y semáforo (6, 7, 10), compromisos TUBO, validación, ausencias (9), felicitaciones y reclamos (8), períodos, metas e informes. *Mostrar*: la tabla «Del Excel a la base» en `modelo_de_datos.md` y recorrer el menú de `arojas`.

**¿Qué pasa si un funcionario intenta ingresar la octava actividad del día?**
El servidor la rechaza con un mensaje que explica la regla y no la guarda; el botón ya aparece desactivado al llegar a 7. Lo verifica RG-07, y RG-06 verifica que la 7.ª sí entra. *Mostrar*: el contador «Ingresos de hoy 1/7» en el formulario.

**¿Y si dos envíos llegan al mismo tiempo cuando lleva 6?**
El conteo y el guardado ocurren en una transacción que bloquea la fila del usuario (`select_for_update`), así el segundo envío espera y ve 7. *Mostrar*: `gestion/views.py`, función `actividad_nueva`.

**¿Cómo funciona el cierre semanal?**
La semana de lunes a viernes se puede ingresar hasta el lunes siguiente; desde el martes, no. El miércoles 04-11 se acepta el lunes 02-11 y se rechaza el domingo 01-11. *Mostrar*: RG-11 en `pruebas/test_matriz.py` (prueba el lunes 09-11 y el martes 10-11).

**¿Por qué una actividad sin teléfono se guarda si no suma?**
El requerimiento dice que no *puntúa*, no que no exista: el trabajo queda registrado para el delegado, pero no cuenta. Un teléfono **mal escrito** sí se rechaza, porque es un error de digitación. *Mostrar*: la columna «Puntaje» del listado con el motivo.

**¿Cómo se detecta que alguien registra «para cumplir»?**
Alertas para el delegado (regla 6): llegar al tope diario, repetir el mismo texto 3 o más veces, ingresar 3 o más actividades con 3 días de atraso, o tener 5 o más sin puntaje. No bloquean: son para conversar. *Mostrar*: tablero de `arojas`.

## 2. Pautas estéticas y funcionales

**¿Qué pautas siguieron?**
Las normas gráficas municipales (color `#920000`, Arial), mensajes con SweetAlert2, confirmación antes de eliminar o cambiar de delegación, advertencia de cambios sin guardar, prevención de doble envío, diseño adaptable a teléfono y accesibilidad (etiquetas, `aria-*`, enlace «Ir al contenido»). *Mostrar*: UI-14 (móvil) y un formulario con errores.

## 3. Base de datos

**¿Cómo pasaron del Excel a una base relacional?**
Cada hoja por cargo se volvió filas de `gestion_metacargo` (período × cargo × ítem); las actividades y el TUBO son una sola tabla; el semáforo se calcula desde las ausencias; el RESUMEN no se guarda, se calcula. *Mostrar*: diagrama ER.

**¿Está normalizada?**
Sí, en 3FN: cada catálogo una vez, sin grupos repetidos, columnas no clave que dependen de toda la clave. Hay **desnormalizaciones deliberadas** documentadas, por ejemplo `puntua` (se calcula una vez para sumar con un índice) y el nombre y teléfono del solicitante (es el contacto en ese momento, no el maestro de vecinos). *Mostrar*: tabla «Desnormalizaciones deliberadas».

**¿Cómo optimizaron?**
Medimos con 60.000 actividades y `EXPLAIN ANALYZE` en MySQL 8. La bandeja de validación bajó de 13,0 ms a 0,5 ms (el índice ahora incluye el orden) y el avance por ítem de 13,7 ms a 2,1 ms (índice cubriente). El tablero hace las mismas consultas con 10 o 500 actividades. *Mostrar*: `explain_mysql8_antes_de_optimizar.txt` contra `explain_mysql8.txt`.

**¿Qué garantiza la base y no solo la aplicación?**
Claves foráneas con `PROTECT`, unicidad sin distinguir mayúsculas, fechas coherentes con `CHECK`, un token único contra doble envío y **un solo período abierto** mediante una columna generada con índice único. *Dato*: lo último lo descubrimos al probar en MySQL, que no admite índices únicos parciales.

## 4. Seguridad

**¿Qué patrones de seguridad aplicaron?**
Control de acceso en tres niveles (rol, delegación, objeto), validación en servidor, CSP estricta, límite de intentos por cuenta y por IP, archivos validados por contenido, auditoría y secretos fuera del código. *Mostrar*: `docs/seguridad/owasp_top10.md`.

**¿Un funcionario puede ver la actividad de otro cambiando el número en la URL?**
No: responde 403 y queda en auditoría (PV-04). Tampoco un delegado de otra delegación (PV-05). *Demostrar*: con `bcastillo`, abrir `/actividades/1/` de otro funcionario.

**¿Y si alguien sube un ejecutable renombrado como PDF?**
Se rechaza: además de la extensión se revisan los primeros bytes del archivo (PE-03). Se guarda con nombre aleatorio y no queda en una carpeta pública.

**¿Para qué sirve la CSP si no tienen scripts en línea?**
Si alguien lograra inyectar un `<script>`, el navegador no lo ejecutaría. Lo comprobamos: las propias herramientas de prueba que usaban `eval()` fueron bloqueadas.

**¿Qué falta?**
HTTPS con dominio (configuración lista), segundo factor para administradores y `pip-audit` automático. Están en la sección «Pendientes conocidos».

## 4.1 Correcciones de la revisión EV2 (`ev2-2.1.0`)

**¿El administrador puede ver o cambiar la contraseña de un usuario?**
No. Las contraseñas se guardan cifradas (hash PBKDF2) y el formulario de usuarios ya no tiene campos de contraseña: al crear una cuenta, la persona recibe un enlace para crear la suya, y si la olvida usa «¿Olvidó su contraseña?». Con el correo real activo, la bandeja de correos tampoco muestra los códigos ni los enlaces (PB-10 a PB-13, PR-23, PR-24). *Demostrar*: con `admin`, editar a `bcastillo` y mostrar que no hay campo de contraseña.

**¿Cómo se hace seguimiento a una atención?**
Toda atención nace **Abierta**. En su ficha se registran notas de seguimiento y se **cierra** con la resolución entregada al vecino (comentario obligatorio, queda quién y cuándo). Una cerrada solo se puede **reabrir** con motivo. El listado filtra por estado y el Excel lo incluye (PT-20 a PT-28). *Demostrar*: con `bcastillo`, abrir una atención abierta, cerrarla y filtrar «Cerradas».

**¿Y la comuna de la delegación?**
Es una lista con las comunas de la Región de Coquimbo que viene en **La Serena** por defecto y se puede cambiar (PI-30, PI-31). *Demostrar*: con `admin`, «Delegaciones → Nuevo».

## 4.2 Observaciones de la revisión EV2 (`ev2-2.2.0`)

**¿Qué muestra ahora la pantalla de períodos?**
El período en curso con su línea de tiempo («Día 35 de 92»), lo que se espera de avance hoy, un resumen de la gestión (actividades, realizadas, por validar, compromisos vencidos) y los 6 parámetros de cálculo explicados. Cada período tiene su detalle con actividades por estado y por mes, el **resultado del equipo por delegación** con su semáforo y las metas por cargo. El delegado solo ve sus delegaciones (PN-01 a PN-05). *Demostrar*: con `emunoz`, Períodos → «Ver detalle del período».

**¿Cómo se filtran los compromisos?**
Compromisos abre una **tabla** con filtros por estado, plazo (vencidas, vencen en 7 días, al día, realizadas), sector, responsable y rango de fechas, además de búsqueda por folio. Lo pendiente aparece primero por urgencia, con los días de atraso. El mismo filtro sirve para el tablero por estado y para exportar a Excel (PK-01 a PK-06). *Demostrar*: con `arojas`, elegir «Plazo: Vencidas» y exportar.

**¿Quiénes son las 3 personas a cargo de la organización?**
Hasta **3 funcionarios municipales encargados**, elegidos entre los usuarios con cargo de la delegación de la organización (por ejemplo, el territorial y el gestor social). Se guardan en una tabla aparte, una fila por encargado con su puesto 1 a 3: la base de datos impide un cuarto encargado y repetir a un funcionario (PG-11), no como columnas, para respetar la 1FN. No son obligatorios: el listado muestra «2 de 3» para saber cuántos faltan. Se busca una organización por el nombre del encargado, cada funcionario puede filtrar «las que tengo a cargo» y en su ficha de usuario se ven sus organizaciones; si deja de trabajar en la delegación, deja de ser encargado (PG-01 a PG-05, PG-12). *Demostrar*: con `arojas`, editar «Junta de Vecinos El Romero».

**¿Qué es el sector del territorio?**
Es la parte del territorio de una delegación, como la columna «TERRITORIO» del TUBO en la matriz Excel. Las listas de Las Compañías (Latorre, Rukalaf, Toqui, Zorrilla) y La Antena (Alfalfares, Antena, Ceres, La Florida) vienen de esa planilla; las demás son de referencia y se ajustan en «Sectores del territorio». Se usa en organizaciones, actividades y en el filtro de compromisos; el servidor rechaza un sector de otra delegación (PG-04, PG-07 a PG-10). *Demostrar*: con `emunoz`, nueva organización: al cambiar la delegación cambia la lista de sectores.

**¿Encontraron errores al hacer estos cambios?**
Sí. La ficha de una organización con fecha de constitución daba **error 500**, porque la ficha común mostraba todas las fechas con hora. Se corrigió y quedó una prueba (PG-06). También se corrigió Alfalfares: la base JJVV lo trae como si fuera delegación, pero la matriz lo lista como sector de La Antena. Ambos están en el plan de pruebas, sección 7.2.

## 4.3 Correcciones de la evaluación de la unidad 3 (`ev3-3.0.0` a `ev3-3.2.0`)

**¿Qué es el TUBO de cartas?**
Es la hoja «TUBO CARTAS» de la matriz («TUBO de seguimiento de cartas · Oficina de Partes»), ahora dentro del sistema. Cada carta que llega a la delegación queda con las mismas columnas de la hoja: fecha, N.º de Oficina de Partes, a quién va dirigida (alcaldesa, delegado u otro), quién la envía y su contacto, la actividad o tema, la fecha de la actividad, el encargado del seguimiento, el estado (en proceso, aprobada, finalizada, no aplica), quién se pronuncia y a qué unidad se derivó. Se ve como TUBO en tarjetas arrastrables o como tabla con filtros, y se exporta a Excel con esas columnas (PY-01 a PY-11, UI-23). *Demostrar*: con `bcastillo`, «Registrar carta» y arrastrarla a «Finalizada».

**¿Cómo se calcula el porcentaje de las cartas?**
Igual que la hoja: cantidad por estado y porcentaje de cada estado sobre las cartas **que aplican**; «No aplica» (solo para conocimiento) no cuenta. Por ejemplo, con 3 en proceso, 1 aprobada, 2 finalizadas y 4 «no aplica», las resueltas son 3 de 6: 50 % (PY-03). El resumen no se guarda: se calcula con una consulta agregada, así nunca queda desactualizado.

**¿Cuándo está vencida una carta, y una solicitud del TUBO?**
Una solicitud del TUBO está vencida cuando pasó su fecha de compromiso sin realizarse, igual que el relleno rojo que la hoja TUBO pone a la fecha. Una carta, cuando sigue en proceso y ya pasó la fecha de la actividad por la que escribieron. En los dos TUBOs, la tarjeta vencida se ve roja en cualquier columna con sus días de atraso, lo próximo (7 días) lleva marca ámbar y el resumen tiene la tarjeta **«Vencidas»**, que filtra solo esas (PW-07, PY-04, UI-24). *Demostrar*: con `arojas`, Compromisos → pulsar «Vencidas».

**¿Por qué antes no se notaba la tarjeta vencida?**
La regla de estilo del color de cada columna tenía la misma prioridad que la de vencida y, por estar después en el CSS, la anulaba: en «En proceso» la vencida quedaba amarilla y en «Pendiente» todas eran rojas. Ahora la regla de vencida es más específica y agrega fondo rojo y la marca con días de atraso (plan de pruebas, sección 7.2, fila 11).

**¿Cómo funciona la columna «Vencido»?**
El TUBO de Compromisos tiene 5 columnas: Ingresado, Pendiente, En proceso, **Vencido** y Realizado. Cuando una solicitud pasa su fecha de compromiso sin realizarse, su tarjeta se pone roja donde esté y se arrastra a «Vencido»; se confirma y se anota el motivo del atraso, que queda en el historial. A esa columna solo entran solicitudes cuya fecha ya pasó: si se intenta con una que está a tiempo, la columna no la recibe, la opción del menú aparece deshabilitada y el servidor la rechaza aunque se fuerce por la URL (PW-09 a PW-12, UI-25). La tarjeta «Vencidas» del resumen cuenta todas las vencidas e indica cuántas ya están en la columna. «Vencido» no cierra la solicitud: sigue contando como no resuelta y, cuando se cumple, pasa a Realizado. *Demostrar*: con `bcastillo`, Compromisos → arrastrar una tarjeta roja de «Pendiente» a «Vencido».

**¿Y en el TUBO de cartas?**
Tiene la misma columna, **«Vencida»**, entre En proceso y Aprobada: ahí va la carta cuya fecha de actividad ya pasó sin respuesta, con la misma regla (solo si la fecha pasó, motivo en el historial). La hoja «TUBO CARTAS» no tenía ese estado; se agregó para que los dos TUBOs funcionen igual. En los porcentajes la carta vencida cuenta entre las que aplican, como pendiente (PY-12 a PY-15, UI-26).

**¿Por qué no se mueven solas a «Vencido»?**
Porque lo pedido es poder moverlas, y el movimiento deja registrado quién lo hizo y el motivo del atraso. Mientras tanto la tarjeta ya se distingue en rojo y la tarjeta «Vencidas» del resumen muestra cuántas faltan por mover.

**¿Qué pasa si el servidor rechaza un movimiento en el tablero?**
La tarjeta vuelve a su columna y se explica el motivo (sin permiso, período cerrado, mismo estado, o «Vencido» para una solicitud que está a tiempo). El servidor revisa todo de nuevo aunque el navegador ya haya movido la tarjeta, y cada movimiento queda en el historial y en la auditoría (PW-03 a PW-05, PY-05, PY-06).

**¿Y el paginador de la pizarra?**
Todos los listados permiten ver 10, 20, 50 o 100 registros por página sin perder la búsqueda ni los filtros. El servidor solo acepta esos valores: pedir 100.000 por la URL vuelve a 10 (PH-01 a PH-03). La búsqueda ya filtraba sola en los mantenedores; ahora también en Compromisos.

## 4.4 Entrega final (EV4, `ev4-4.1.0`)

**¿Cómo se conecta la app móvil con el sistema?**
Por una API REST del mismo servidor (`/api/v1/`), en JSON. La app inicia sesión con usuario y contraseña y recibe un token que envía en cada llamada; el servidor guarda solo la huella SHA-256 del token, que vence en 7 días y se invalida al cerrar sesión o cambiar la contraseña. *Mostrar*: `docs/movil/notas_app_movil.md` y las pruebas AM-02 a AM-08.

**¿La app tiene sus propias reglas?**
No: la web y la API usan las mismas funciones (`gestion/servicios.py`). Quién sube evidencias, quién aprueba, el tamaño y tipo de archivo, el período cerrado: todo lo decide el servidor. Aunque alguien modificara la app, no podría saltarse una regla (AM-09 a AM-16).

**¿Quién aprueba las evidencias?**
El delegado y, desde esta entrega, la coordinación, en la web o en la app. Nadie aprueba lo propio. La bandeja muestra primero lo que trae foto, con la miniatura. Si se rechaza, el motivo es obligatorio; cuando el funcionario sube la foto corregida, vuelve a revisión marcada como corregida (AM-13, AM-14, AC-01 a AC-03, UI-27).

**¿Cómo tienen HTTPS si no tienen dominio?**
Con un certificado gratuito de Let's Encrypt emitido para la IP elástica, que Nginx usa en la propia instancia (TLS 1.2 y 1.3; HTTP redirige a HTTPS). HTTPS es necesario para la app: Android y iPhone bloquean por defecto las conexiones sin cifrar. Los certificados para una IP duran 6 días, por eso la renovación es automática: un temporizador revisa al encender la instancia y cada 4 horas, y Nginx se recarga solo (`deploy/configurar_https.sh`).

**¿Por qué no usaron CloudFront?**
Era el plan, y el código lo soporta (`SGR_CLOUDFRONT`, prueba AM-07), pero el rol del Learner Lab no permite crear distribuciones: AWS respondió `AccessDenied` en `CreateDistribution`. Let's Encrypt da el mismo resultado para el usuario, sin costo y sin servicios extra de AWS. Con una cuenta normal y un dominio municipal se podría usar CloudFront o un certificado de 90 días para el dominio.

**¿Cómo comprobaron la seguridad de lo publicado?**
Con pruebas basadas en OWASP Top 10: las automáticas (AM, AC, SG, PP, PD, PE) y `scripts/verificar_despliegue.py` contra la URL de AWS, que revisa HTTPS, cabeceras, cookies seguras, que las pantallas y la API exijan sesión y que no haya panel ni carpeta de archivos expuestos. *Mostrar*: su salida y `docs/seguridad/owasp_top10.md`.

**¿Los datos de la demostración son reales?**
No. Nombres verosímiles pero ficticios, correos `@example.test`, metas tomadas de la matriz y 4 fotos de evidencia sintéticas (ilustraciones marcadas como de demostración). La base JJVV y el Excel reales no están en AWS ni en el repositorio.

## 5. Trabajo en equipo y entorno

**¿Cómo se organizaron?**
Ramas por tema, PR con revisión antes de unir a `main` y pruebas en verde como condición. *Mostrar*: `CONTRIBUTING.md` y el PR de la matriz SGR.

**¿Cómo se instala desde cero?**
Cinco comandos con SQLite o el script `instalar_ec2.sh` en AWS. *Mostrar*: `docs/instalacion.md` y, si hay tiempo, `/salud/`.

## 6. Pruebas

**¿Cuántas pruebas tienen y qué cubren?**
336 automáticas (309 funcionales + 27 en navegador), todas aprobadas, también contra MySQL 8. 84 casos funcionales con trazabilidad a cada regla. *Mostrar*: hoja «Matriz funcional».

**¿Probaron los bordes?**
Sí: 7.º y 8.º ingreso, lunes y martes del cierre, exactamente 120 % y más, ausencia que empieza antes del período, 4 felicitaciones (cuentan 3), total que no baja de 0. *Mostrar*: sección 5 del plan de pruebas.

**¿Qué resultados no fueron los esperados?**
Dieciocho diferencias encontradas y corregidas o documentadas, entre ellas la restricción ignorada por MySQL y dos consultas lentas. También diferencias entre el correo y el Excel (tope 120 % vs 150 %, ponderadores que sumaban 85 %), que dejamos configurables por período. *Mostrar*: sección 7 del plan.

**¿Cuánta carga soporta?**
En la t3.small, 0 % de errores hasta 100 usuarios simultáneos; responde bien hasta unos 25 y degrada después por los inicios de sesión simultáneos. La carga real esperada (≈ 40 funcionarios que no entran todos en el mismo segundo) está dentro de ese margen.

## 7. Recomendaciones

**¿Qué recomiendan a la municipalidad?**
Confirmar los parámetros que difieren entre el correo y el Excel, verificar las organizaciones «por verificar», usar un dominio municipal, publicar la app para iPhone, subir a 2 vCPU si se agregan delegaciones, respaldo diario y CI con pruebas en cada cambio. *Mostrar*: sección 8 del plan.

---

## Demostración sugerida (5 minutos)

Para la presentación final (10 minutos en total) el guion corto está en `docs/entrega_final/checklist_ev4.md` (sección 4). Pasos del flujo EV4:

- **App** (`bcastillo`): abrir un compromiso → tomar y subir la foto → marcarlo realizado.
- **Web o app** (`emunoz`, Delegación Rural): **Validación** → el compromiso aparece primero con su foto → aprobar (o rechazar con motivo y mostrar que vuelve corregido).

Demostración larga de la matriz:

1. `bcastillo`: registrar una atención social con nombre y teléfono → suma. Registrar una coordinación → no suma, con motivo.
2. `bcastillo`: intentar una fecha de la semana pasada → mensaje de semana cerrada.
3. `arojas`: tablero del equipo, alertas, ficha con un ítem en «Tope 120 %».
4. `arojas`: rechazar una actividad con motivo → baja el avance del funcionario.
5. `arojas`: registrar una ausencia → la meta ajustada baja en el semáforo.
6. `arojas`: Compromisos → tarjeta «Vencidas» (en rojo con sus días de atraso) → arrastrar una tarjeta roja de «Pendiente» a la columna **«Vencido»** con el motivo del atraso → intentar con una que está a tiempo (no entra) → arrastrar una de «Vencido» a «Realizado» → el contador baja.
7. `bcastillo`: TUBO de cartas → «Registrar carta» con la fecha de la actividad de ayer → aparece vencida → arrastrarla a la columna **«Vencida»** con el motivo → después a «Finalizada» → sube el porcentaje de resueltas.
8. Terminal: `python manage.py test pruebas.test_matriz pruebas.test_tubo_cartas pruebas.test_tubo_arrastrable pruebas.test_api_movil` → pruebas en verde.
