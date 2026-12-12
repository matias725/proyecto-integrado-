# SGR · Sistema de Gestión de Resultados — La Serena

Sistema web para registrar y supervisar la gestión de las **delegaciones municipales de la Ilustre Municipalidad de La Serena**: atenciones a vecinos y vecinas, catálogos de atención, usuarios, roles y permisos por delegación.

Proyecto Integrado · INACAP 2026 · **Entrega final (EV4)** · versión `ev4-4.1.0`: incorpora la **matriz SGR** del nuevo requerimiento de la Coordinación de Delegaciones, con su TUBO de trabajo y su **TUBO de cartas**, la **API para la app móvil** y la publicación por **HTTPS** en AWS.

**Entrega final (EV4, `ev4-4.1.0`):**
- **API REST para la app móvil** (`/api/v1/`): inicio de sesión con token, compromisos del funcionario, **subida de fotografías de evidencia** desde el teléfono, mover en el TUBO y **aprobación o rechazo** por la coordinación o el delegado. Las reglas son las mismas de la web. Guía para quien programa la app: [`docs/movil/notas_app_movil.md`](docs/movil/notas_app_movil.md).
- **App móvil para Android, iPhone y tablet** ([`movil/`](movil/README.md), React Native con Expo SDK 58): el funcionario toma o elige la foto de evidencia, la sube y marca el compromiso realizado; la coordinación aprueba o rechaza con motivo. En tablet, lista y detalle lado a lado. 128 pruebas de la app más 17 de integración contra la API real ([resultados](docs/movil/pruebas_app_movil.md)).
- **La coordinación aprueba las evidencias** (antes solo el delegado), desde la web o la app. La bandeja de validación muestra primero las actividades con foto, con su **vista previa**; si se rechaza, el funcionario sube una nueva foto y vuelve a revisión marcada como corregida.
- **HTTPS** en https://3.211.71.204 con un certificado gratuito de Let's Encrypt para la IP elástica (TLS 1.2/1.3, renovación automática, cookies seguras, HSTS); por HTTP redirige a la dirección segura. CloudFront no está permitido en el Learner Lab.
- La contraseña de las cuentas de demostración se define en el servidor (no en el repositorio) y la pantalla de acceso puede ocultarla.
- Fotografías **sintéticas** de demostración para que la bandeja de aprobación muestre evidencias con sentido.
- Instrucciones del docente para la entrega final y estado de cada punto: [`docs/entrega_final/checklist_ev4.md`](docs/entrega_final/checklist_ev4.md).

**Correcciones de la revisión EV2 (`ev2-2.1.0`):** la comuna de la delegación se elige en una lista y viene en La Serena por defecto; las atenciones tienen seguimiento con estado abierta/cerrada; el administrador ya no puede definir ni cambiar contraseñas ajenas.

**Observaciones de la revisión EV2 (`ev2-2.2.0`):** la pantalla de períodos muestra la línea de tiempo del trimestre, sus parámetros y un detalle por delegación y cargo; Compromisos (TUBO) tiene una tabla con filtros (estado, plazo, sector, responsable, fechas) y exportación; cada organización tiene hasta **3 funcionarios municipales encargados** (de su delegación); y el territorio incluye el **sector** (catálogo «Sectores del territorio», con las listas de Las Compañías y La Antena tomadas de la matriz Excel).

**Correcciones del profesor tras la presentación:** cada organización registra su **directiva vecinal** (presidente, tesorero y encargado) vinculada a los vecinos por RUT; el **TUBO completo vive en Compromisos**, que abre en tarjetas por estado; desde una atención se puede **«Enviar a compromiso»** y llega al TUBO como solicitud ingresada; y el **trimestre en curso** se ve siempre en la cabecera, para todos los usuarios.

**Correcciones de la evaluación de la unidad 3 (`ev3-3.0.0`):**
- **TUBO de cartas** (hoja «TUBO CARTAS» de la matriz): registro y seguimiento de las cartas que llegan por Oficina de Partes, con las mismas columnas de la hoja (fecha, N.º, para, remite, fono, actividad o tema, fecha de la actividad, encargado de seguimiento, estado, pronunciamiento, derivada a, observación). Se ve en tarjetas arrastrables (En proceso, Aprobada, Finalizada, No aplica) o en tabla con filtros, y su resumen calcula los porcentajes sobre las cartas que aplican, igual que la hoja.
- **Tarjeta vencida en el TUBO:** el resumen de Compromisos tiene su propia tarjeta **«Vencidas»**, que filtra solo esas, y cada solicitud vencida se ve roja en cualquier columna, con los días de atraso; las que vencen en 7 días llevan una marca ámbar. Equivale al relleno rojo que la hoja TUBO pone a la fecha de compromiso pasada.
- **Paginador 10 / 20 / 50 / 100** en todos los listados (pizarra «corregir próxima entrega») y búsqueda automática también en Compromisos.
- **Columna «Vencido» en el TUBO (`ev3-3.1.0`):** el TUBO de Compromisos tiene 5 columnas (Ingresado, Pendiente, En proceso, **Vencido**, Realizado). Una solicitud cuya fecha de compromiso ya pasó se arrastra a «Vencido» (o se envía con «Mover a…»); se pide confirmar y se anota el motivo del atraso, que queda en el historial. Una solicitud que todavía está a tiempo no entra en esa columna. Desde «Vencido» se puede cerrar después como realizada. El **TUBO de cartas** tiene la misma columna, **«Vencida»** (`ev3-3.2.0`), para las cartas cuya fecha de actividad ya pasó sin respuesta.

| Documento | Para qué |
|---|---|
| [Entrega final EV4](docs/entrega_final/checklist_ev4.md) | Instrucciones del docente, reparto y dónde está cada material |
| [Notas para la app móvil](docs/movil/notas_app_movil.md) | API, pantallas, ejemplos de código y guion de la demostración |
| [App móvil](movil/README.md) · [pruebas de la app](docs/movil/pruebas_app_movil.md) | Cómo ejecutarla (Expo Go o APK), estructura, pruebas y capturas |
| [Manual de configuración e instalación](docs/instalacion.md) | Requisitos, versiones, variables, base de datos, local, AWS con HTTPS y verificación |
| [Manual de usuario](docs/manuales/manual_de_usuario.md) | Cómo usa el sistema cada perfil, con capturas |
| [Manual técnico](docs/manuales/manual_tecnico.md) | Arquitectura, dónde vive cada regla, cómo extender |
| [Modelo de datos](docs/bd/modelo_de_datos.md) | Diagrama ER, normalización, índices y EXPLAIN |
| [Seguridad](docs/seguridad/owasp_top10.md) | Controles por riesgo OWASP Top 10 |
| [Plan de pruebas](docs/pruebas/plan_de_pruebas_ev2.md) | Estrategia, trazabilidad, resultados y comparación |
| [Cómo colaborar](CONTRIBUTING.md) | Ramas, commits, PR y pruebas |

| Integrante | Responsabilidad principal en la EV2 |
|---|---|
| **Alexis Muñoz** | Acceso, recuperación de contraseña, roles y permisos |
| **Matías Zepeda** | Mantenedores (CRUD), listados y exportación a Excel |
| **Carlos Araya** | Ingreso de atención, pruebas funcionales y de estrés, despliegue en AWS |

> Todos los datos de la aplicación son **ficticios** (RUT, nombres, correos `@example.test`).

---

## 1. Qué incluye esta entrega

| Módulo | Estado | Detalle |
|---|---|---|
| Inicio de sesión | **Operativo** | Usuario **o** correo + contraseña, bloqueo temporal tras 5 intentos fallidos, cierre de sesión, auditoría |
| Recuperación de contraseña | **Operativo** | 3 pasos: código de 6 dígitos por correo (vence en 10 min, reenvío a los 45 s, máximo 5 intentos y 5 códigos por hora), nueva contraseña con requisitos |
| Delegaciones | **Operativo** | CRUD completo, búsqueda, paginador, Excel |
| Roles y permisos | **Operativo** | CRUD + matriz de permisos por módulo y acción; alcance global o por delegación |
| Usuarios | **Operativo** | CRUD, rol, delegaciones autorizadas, contraseña con requisitos. Al crear una cuenta, la persona recibe un **correo de bienvenida** con un enlace de un solo uso (72 h) para crear su propia contraseña |
| Ítems y metas (ítems) | **Operativo** | CRUD de ítems de medición |
| Tipo de Atención | **Operativo** | CRUD; no se desactiva si tiene sub atenciones activas |
| Sub Atención | **Operativo** | CRUD; asociada a un tipo activo, nombre único dentro del tipo |
| Ingreso de atención | **Operativo** | Lista dependiente tipo → sub atención, delegación/responsable/fecha automáticos, folio, sin doble envío |
| Listado de atenciones | **Operativo** | Filtrado por la delegación activa, búsqueda por folio/RUT/nombre, Excel |
| Auditoría | **Operativo** | Solo lectura, filtros y Excel |
| Correo de recuperación | **Operativo** | Envío real por Gmail (SMTP) y copia en la Bandeja de correos de prueba (solo Superadministrador); ver sección 4 |
| **Matriz SGR: registro de actividades** | **Operativo** | Reemplaza el Excel trimestral. Aplica las 10 reglas del nuevo requerimiento: sin puntaje si lo pide el delegado (1), nombre y teléfono obligatorios para sumar (2), máximo 7 ingresos por día (3), cierre semanal el lunes (4), gestiones previas sin puntaje (5) |
| **Matriz SGR: tablero y semáforo** | **Operativo** | Cumplimiento por ítem con tope de 120 % (7), semáforo contra lo esperado al día, alertas de registro «para cumplir» (6) y resultado del equipo (10) |
| Compromisos (TUBO) | **Operativo** | Solicitudes con fecha de compromiso en tarjetas arrastrables o tabla; tarjeta «Vencidas» y marca roja con días de atraso; ítem TUBO medido como % de resueltas |
| **TUBO de cartas** | **Operativo** | Hoja «TUBO CARTAS»: cartas de Oficina de Partes con su seguimiento (En proceso, Aprobada, Finalizada, No aplica), pronunciamiento y derivación; tarjetas arrastrables, tabla con filtros, vencidas y Excel |
| Evidencias | **Operativo** | JPG, PNG y PDF validados por contenido, nombre aleatorio, descarga solo con permiso sobre la actividad |
| Validación | **Operativo** | El delegado o la coordinación aprueban o rechazan con motivo, viendo la foto de la evidencia; nadie valida lo propio; la corrección vuelve a revisión |
| API para la app móvil | **Operativo** | `/api/v1/` con token: compromisos, subida de fotos, mover en el TUBO, aprobar o rechazar (EV4) |
| **App móvil** (Android, iPhone, tablet) | **Operativo** | `movil/`: foto de evidencia con cámara o galería, marcar realizado, bandeja de validación, aprobar o rechazar; vista dividida en tablet; «Mi cumplimiento» (o «Resultado del equipo»), insignia «Suma / No suma» y filtro «Sin foto»; colores y palabras de la web. Abierta en iPhone (Expo Go) y tablet Android (APK 1.0.0); falta probar el APK 1.2.0 |
| Ausencias del equipo | **Operativo** | Solo el delegado; ajustan la meta a los días efectivos (9) |
| Felicitaciones y reclamos | **Operativo** | Solo el delegado y con respaldo formal (8); +10 % (máx. 3) y −20 % |
| Períodos y metas | **Operativo** | Trimestres con sus parámetros, un solo período abierto (también en la base), metas y ponderadores por cargo que suman 100 %, copia desde el período anterior |
| Organizaciones | **Operativo** | Base JJVV y organizaciones funcionales por territorio; importador con limpieza y observaciones (`sgr_importar_organizaciones`) |
| Informes e historial por vecino | **Operativo** | Matriz completa del período en pantalla y Excel; historial de atenciones por RUT |
| Despliegue en AWS | **Operativo** | https://3.211.71.204 · EC2 + Nginx (HTTPS, Let's Encrypt) + Gunicorn + MySQL 8 (sección 6) |

### Perfiles de evaluación

La contraseña de las cuentas de evaluación **no se publica aquí**: en una instalación local es la de `CLAVE_DEMO` (`cuentas/inicial.py`) o la que se indique con `SGR_CLAVE_DEMO`; en AWS se define en el `.env` del servidor y el equipo la entrega a la comisión. Los usuarios se muestran en la pantalla de acceso mientras `SGR_CUENTAS_DEMO=1`.

| Usuario | Rol | Delegaciones | Qué demuestra |
|---|---|---|---|
| `admin` | Superadministrador | todas (global) | Todos los módulos, roles, auditoría y bandeja de correos |
| `emunoz` | Coordinador | todas (global) | Mantiene catálogos; **aprueba las evidencias de los compromisos** (web y app); consulta usuarios, roles y auditoría |
| `arojas` | Delegado municipal | DEL06 Rural y DEL03 La Antena | **Selector de delegación**; valida, registra ausencias y felicitaciones, ve al equipo |
| `bcastillo` | Funcionario | DEL06 Rural | **Contexto fijo**; registra actividades y atenciones de su delegación |
| `lectura` | Consultor | todas (global) | Solo lectura |
| `dfuentes` | Funcionario | DEL01 Centro | Cuenta **inactiva**: no puede ingresar |

---

## 2. Requisitos

- Python 3.11 o superior
- MySQL 8 (servidor) — en desarrollo se puede usar SQLite sin instalar nada
- Git

## 3. Instalación local

```bash
git clone <URL-del-repositorio> sgr && cd sgr
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                 # Windows: copy .env.example .env
# Edite .env: para desarrollo basta con SGR_DEBUG=1

python manage.py migrate
python manage.py sgr_inicializar --demo   # permisos, roles, catálogos y cuentas de evaluación
python manage.py runserver
```

Abrir `http://127.0.0.1:8000`.

`sgr_inicializar` es idempotente: puede ejecutarse varias veces sin duplicar datos. Sin `--demo` carga solo permisos, roles y catálogos (sin cuentas ni atenciones).

## 4. Configuración

Toda la configuración se lee de variables de entorno (archivo `.env`, que **no** se sube al repositorio). La plantilla comentada es [`.env.example`](.env.example). Las más importantes:

| Variable | Uso |
|---|---|
| `SGR_DEBUG` | `1` solo en desarrollo |
| `SGR_SECRET_KEY` | Obligatoria en el servidor |
| `SGR_HOSTS`, `SGR_CSRF_ORIGENES` | IP pública o dominio de AWS |
| `SGR_DB_MOTOR=mysql` y `SGR_DB_*` | Conexión a MySQL 8 |
| `SGR_CORREO_BACKEND`, `SGR_SMTP_*` | Correo real (por defecto, bandeja de prueba) |
| `SGR_HTTPS=1` | Cookies seguras, redirección y HSTS cuando hay certificado |

### Correo (códigos de recuperación)

Sin configurar SMTP, los correos quedan solo en la **Bandeja de correos de prueba** (menú Control, usuario `admin`). Para que el código llegue al buzón real:

1. En la cuenta de Google que enviará los correos: activar la verificación en 2 pasos y crear una **contraseña de aplicación** en https://myaccount.google.com/apppasswords.
2. En el servidor: `sudo bash /opt/sgr/app/deploy/configurar_correo.sh` (pide el Gmail y la contraseña de aplicación sin mostrarla, la guarda solo en `/opt/sgr/.env` y envía un correo de prueba).
3. En el sistema, como `admin`: **Usuarios → editar** la cuenta que se usará en la demostración y poner un correo real. Las cuentas de evaluación usan `@example.test`, que no recibe correos.

Si Gmail rechaza el envío, la recuperación sigue funcionando: el error queda en `journalctl -u sgr` y el código se puede ver en la bandeja de prueba.

### Base de datos

- Esquema: se crea con `python manage.py migrate`.
- Script SQL equivalente (MySQL 8): [`docs/bd/sgr_ev2_esquema_mysql.sql`](docs/bd/sgr_ev2_esquema_mysql.sql).
- Creación de la base y del usuario de la aplicación: [`scripts/mysql_crear_bd.sql`](scripts/mysql_crear_bd.sql).

### Logo institucional

La interfaz sigue las normas gráficas de la Municipalidad (color institucional `#920000`, tipografía Arial). El logo oficial **no se incluye** para no reproducirlo de forma no autorizada: coloque el archivo oficial como `static/img/logo-municipalidad.png` y el sistema lo mostrará automáticamente (ver `static/img/LEEME.txt`).

---

## 5. Pruebas

```bash
python manage.py test pruebas            # 309 pruebas funcionales automatizadas (≈ 60 s)
pip install -r requirements-dev.txt && playwright install chromium
python manage.py test pruebas_ui         # 27 pruebas de interfaz en navegador real (SweetAlert2, CSP, doble envío, arrastrar en los TUBOs, fotos en la bandeja…)
```

Plan de pruebas completo, trazabilidad con las reglas y comparación obtenido vs esperado: [`docs/pruebas/plan_de_pruebas_ev2.md`](docs/pruebas/plan_de_pruebas_ev2.md).

| Grupo | Archivo | Qué cubre |
|---|---|---|
| PA | `pruebas/test_acceso.py` | Acceso correcto/incorrecto, campos vacíos, cuenta inactiva, bloqueo, logout, rutas protegidas |
| PR | `pruebas/test_recuperacion.py` | Código válido, incorrecto, vencido, reutilizado, reenvío, límites, requisitos de contraseña |
| PC · PI · PL | `pruebas/test_mantenedores.py` | CRUD de los 6 mantenedores, integridad de relaciones, búsqueda, paginación, Excel |
| PP · PD | `pruebas/test_permisos.py` | Menú por rol, 403 al alterar rutas, escalada de privilegios, contexto de delegación |
| PT | `pruebas/test_atenciones.py` | Ingreso de atención, lista dependiente, doble envío, alcance por delegación |
| PS · PU · PX | `pruebas/test_sistema.py` | Mensajes SweetAlert2, auditoría, salud, CSRF, módulos de la matriz operativos |
| PW | `pruebas/test_tubo_arrastrable.py` | TUBO en tarjetas: mover solicitudes, permisos, período cerrado, tarjeta «Vencidas» y marcas de plazo |
| PY | `pruebas/test_tubo_cartas.py` | TUBO de cartas: registro y validaciones, resumen como la hoja, vencidas, mover, permisos, ficha, filtros y Excel |
| PH | `pruebas/test_paginacion.py` | Paginador 10/20/50/100 en todos los listados, conservando búsqueda y filtros |
| AM · AC | `pruebas/test_api_movil.py` | API de la app: token, bloqueo, límite por IP (detrás de Nginx o de CloudFront), alcance, fotos válidas e inválidas, aprobación y corrección; aprobación de la coordinación en la web y contraseña de demostración |
| RG · PM · PV · PE · PO · PF | `pruebas/test_matriz.py` | Las 10 reglas con sus bordes, cálculo de la matriz, validación, acceso por objeto, evidencias, importación JJVV, consultas sin N+1 |
| SG | `pruebas/test_seguridad.py` | CSP y cabeceras, `no-store`, límite de intentos por IP, `X-Forwarded-For` falso |
| UI | `pruebas_ui/test_interfaz.py` | Diálogos y confirmaciones en el navegador, con capturas en `docs/pruebas/evidencias/` |

Las pruebas también se ejecutaron contra **MySQL 8.0** (`SGR_DB_MOTOR=mysql`), con el mismo resultado: [`docs/pruebas/ejecucion_mysql8.txt`](docs/pruebas/ejecucion_mysql8.txt).

- Matriz de pruebas funcionales: [`docs/pruebas/matriz_pruebas_sgr_ev2.xlsx`](docs/pruebas/matriz_pruebas_sgr_ev2.xlsx)
- Pruebas de estrés (Locust, carga progresiva 10 → 100 usuarios): [`pruebas_estres/`](pruebas_estres/) y resultados en [`docs/pruebas/estres/`](docs/pruebas/estres/)

```bash
bash pruebas_estres/ejecutar.sh http://IP-O-DOMINIO 90    # 4 etapas de 90 s
```

### Resultado de estrés en AWS (EC2 t3.small, 17-10-2026)

Locust desde un equipo en Chile contra http://34.232.208.74, 4 etapas de 90 s. Detalle en [`docs/pruebas/estres/aws/`](docs/pruebas/estres/aws/) y en la hoja «Umbrales» de la matriz.

| Usuarios | Solicitudes | Req/s | Promedio | p95 | Errores | CPU servidor (prom.) |
|---|---|---|---|---|---|---|
| 10 | 478 | 5,3 | 243 ms | 320 ms | 0 % | 13 % |
| 25 | 1 100 | 12,2 | 514 ms | 3,7 s | 0 % | 31 % |
| 50 | 1 670 | 18,5 | 1,2 s | 5,6 s | 0 % | 59 % |
| 100 | 1 216 | 13,5 | 6,0 s | 38 s | 0 % | 93 % |

- **Sin errores** en ninguna etapa y `/salud/` respondió 200 en < 0,6 s tras cada etapa (recuperación correcta).
- **Degradación** desde 25-50 usuarios, causada por los inicios de sesión simultáneos (hash PBKDF2 de la contraseña, intensivo en CPU). Ya autenticados, la mediana de las páginas se mantiene en ~160-220 ms (incluye ~150 ms de red Chile → us-east-1).
- **Límite seguro** observado en esta instancia: ~50 usuarios concurrentes. Para más carga: instancia con más vCPU o dos instancias tras un balanceador.

---

## 6. Despliegue en AWS

Arquitectura: **EC2 (Ubuntu 24.04) con Nginx (HTTPS con certificado de Let's Encrypt) + Gunicorn + MySQL 8**, con los secretos solo en `/opt/sgr/.env` del servidor. Detalle paso a paso: [manual de configuración e instalación](docs/instalacion.md).

| Archivo | Función |
|---|---|
| `deploy/instalar_ec2.sh` | Instala dependencias, MySQL, crea `.env` con claves aleatorias, migra, carga datos y deja los servicios en marcha |
| `deploy/sgr.service` | Servicio systemd de Gunicorn |
| `deploy/nginx-sgr.conf` | Proxy inverso y archivos estáticos |
| `deploy/actualizar.sh` | Publica una nueva versión (`git pull` + migraciones + reinicio) |
| `deploy/configurar_https.sh` | (EV4, en la instancia) HTTPS con Let's Encrypt: certificado, Nginx (`nginx-sgr-https.conf`), renovación automática y `SGR_HTTPS=1` |
| `deploy/crear_cloudfront.sh` · `configurar_cloudfront.sh` | (EV4, alternativa) HTTPS con CloudFront para una cuenta AWS normal; el Learner Lab no permite crear distribuciones |
| `scripts/verificar_despliegue.py` | (EV4) Comprueba el sistema publicado: salud, HTTPS, cabeceras de seguridad, sesión y API |
| `gunicorn.conf.py` | Procesos y tiempos de Gunicorn |

Pasos resumidos:

1. Crear una instancia EC2 Ubuntu 24.04 (t3.small o t3.micro) con un grupo de seguridad que permita **HTTP 80** y **HTTPS 443** desde Internet y **SSH 22** solo desde la IP del equipo.
2. Asignar una **IP elástica**.
3. Conectarse por SSH y ejecutar `sudo bash instalar_ec2.sh <URL-del-repositorio>` (el script está en `deploy/`).
   También acepta una carpeta: subir el código con `scp` y ejecutar `sudo bash deploy/instalar_ec2.sh /tmp/sgr`.
4. Activar HTTPS: `sudo bash /opt/sgr/app/deploy/configurar_https.sh IP-ELÁSTICA` (acepta el Acuerdo de Suscriptor de Let's Encrypt; sin correo).
5. Verificar con `python scripts/verificar_despliegue.py https://IP-ELÁSTICA` e ingresar con las cuentas de evaluación.

**URL pública:** https://3.211.71.204/ (http://3.211.71.204/ redirige a ella) · **API de la app:** https://3.211.71.204/api/v1/ · **Versión publicada:** `ev4-4.1.0` · **Salud:** https://3.211.71.204/salud/ · **Acceso:** cuentas de la sección 1.

### Componentes publicados (AWS Academy Learner Lab, región us-east-1)

| Recurso | Valor |
|---|---|
| Instancia EC2 | `sgr-laserena-ev2` · t3.small · Ubuntu 24.04 LTS · disco gp3 20 GB · perfil `LabInstanceProfile` |
| IP elástica | 3.211.71.204 |
| Grupo de seguridad | `sgr-ev2-sg`: HTTP 80 y HTTPS 443 abiertos; SSH 22 solo desde EC2 Instance Connect (18.206.107.24/29) |
| Par de llaves | `vockey` del Learner Lab (el archivo `.pem` no se sube al repositorio) |
| Servicios | `nginx` (443 con TLS; 80 redirige) → `sgr` (Gunicorn, 127.0.0.1:8000, 3 workers) → `mysql` (local, base `sgr_laserena`) |
| Certificado HTTPS | Let's Encrypt para la IP 3.211.71.204 (6 días, se renueva solo con `sgr-certificado.timer`; Certbot en `/opt/certbot`) |
| Secretos | `/opt/sgr/.env` (permisos 600), generados por `instalar_ec2.sh` |
| Código | Repositorio Git en `/opt/sgr/app` (la primera instalación fue desde un paquete en un bucket S3 privado; desde la EV3 se actualiza con `git pull`) |

> La versión EV2 se publicó primero en la cuenta de otro integrante (http://34.232.208.74, donde también se hicieron las pruebas de estrés). Al agotarse ese crédito se reinstaló desde cero en esta cuenta con el mismo `instalar_ec2.sh`.

Actualizar a una nueva versión: `sudo bash /opt/sgr/app/deploy/actualizar.sh` (descarga lo último de la rama con `git pull`, aplica migraciones y permisos y reinicia el servicio).

> En AWS Academy la instancia se detiene al cerrar el laboratorio; la IP elástica se conserva. Al iniciar el laboratorio, encender la instancia: los servicios arrancan solos.

---

## 7. Estructura del proyecto

```
sgr/            configuración de Django (settings por variables de entorno)
cuentas/        usuario, roles, permisos, acceso, recuperación, contexto de delegación
catalogos/      delegaciones, ítems, tipos y sub atenciones
atenciones/     ingreso y listado de atenciones
core/           motor de mantenedores (CRUD), Excel, auditoría y cabeceras de seguridad
gestion/        matriz SGR: períodos, metas, actividades, TUBO, evidencias, ausencias,
                felicitaciones, organizaciones; reglas.py y calculos.py
templates/      plantillas (layout institucional, parciales, pantallas)
static/         CSS, JS, SweetAlert2 y Bootstrap Icons (servidos localmente)
pruebas/        pruebas automatizadas · pruebas_ui/ navegador · pruebas_estres/ Locust
deploy/         archivos de despliegue en AWS · scripts/ SQL de creación
docs/           modelo de datos, seguridad (OWASP), pruebas, manuales e instalación
```

## 8. Seguridad aplicada

- Contraseñas con hash (PBKDF2) y requisitos: 8+ caracteres, mayúscula, minúscula, número y carácter especial.
- Mensajes de acceso y recuperación que no revelan si una cuenta existe; códigos guardados con hash.
- Cada vista declara el módulo y la acción que exige; el servidor responde **403** y registra en auditoría cualquier intento fuera del perfil o de la delegación autorizada.
- La delegación, el responsable y la fecha de una atención se asignan en el servidor, nunca desde el formulario.
- Protección CSRF, cookies `HttpOnly`, `X-Frame-Options: DENY`, sin inyección de fórmulas en Excel, exportaciones sin contraseñas ni tokens.
- **Content-Security-Policy** estricta (sin scripts ni estilos en línea), `Permissions-Policy` y `Cache-Control: no-store` con sesión.
- **Límite de intentos por IP** en acceso y recuperación, además del bloqueo por cuenta.
- **Acceso por objeto** en la matriz: un funcionario solo ve, edita o adjunta a sus actividades; las evidencias se entregan tras validar el alcance.
- Detalle por riesgo en la [matriz OWASP Top 10](docs/seguridad/owasp_top10.md).
- Secretos fuera del código (`.env` en `.gitignore`).
