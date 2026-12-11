# Manual de configuración e instalación

Cómo levantar el SGR en un computador o publicarlo en AWS, y cómo comprobar que funciona. Todas las formas usan el
mismo código; cambia solo el archivo `.env`. **Este manual no contiene contraseñas, claves de acceso ni
credenciales**: los secretos viven solo en el `.env` de cada instalación (que nunca se sube al repositorio).

| Dato | Valor |
|---|---|
| Sistema publicado (EV4) | **https://3.211.71.204/** (HTTPS con certificado de Let's Encrypt para la IP elástica) |
| Por HTTP | http://3.211.71.204/ redirige a la dirección HTTPS |
| Estado del servicio | https://3.211.71.204/salud/ |
| API de la app móvil | https://3.211.71.204/api/v1/ |
| Versión | `ev4-4.0.0` (pie de cada página y `/salud/`) |
| Repositorio | https://github.com/matias725/proyecto-integrado- |

| Opción | Para qué | Base de datos | Tiempo |
|---|---|---|---|
| [A. Local rápida](#a-instalación-local-rápida-sqlite) | Revisar el sistema o desarrollar | SQLite (sin instalar nada) | 5 min |
| [B. Local con MySQL](#b-instalación-local-con-mysql-8) | Probar como en producción | MySQL 8 | 15 min |
| [C. AWS EC2](#c-despliegue-en-aws-ec2) | Publicar | MySQL 8 en la instancia | 20 min |
| [D. HTTPS con Let's Encrypt](#d-https-con-lets-encrypt-ev4) | Publicar con HTTPS (necesario para la app móvil) | — | 5 min |

---

## 1. Requisitos de hardware y software

| Entorno | Hardware | Software |
|---|---|---|
| Computador de desarrollo | 4 GB de RAM, 2 GB libres | Windows 10/11, macOS o Linux; **Python 3.11 a 3.13**; **Git**; MySQL 8 solo para la opción B |
| Servidor AWS | EC2 **t3.small** (2 vCPU, 2 GB RAM), disco gp3 **20 GB** | Ubuntu Server **24.04 LTS** (el script instala el resto) |
| Pruebas de interfaz y estrés (opcional) | — | `requirements-dev.txt` (Playwright con Chromium y Locust) |
| Navegadores probados | — | Chrome, Edge y Firefox recientes; Chrome en Android |

## 2. Versiones utilizadas

| Componente | Versión | Dónde se define |
|---|---|---|
| Python | 3.12 en el servidor (probado con 3.11, 3.12 y 3.13) | Ubuntu 24.04 |
| Django | 5.2 LTS (5.2.20 al publicar; soporte de seguridad hasta abril de 2028) | `requirements.txt` (`>=5.2,<6.0`) |
| Gunicorn | 23 o superior (26.x al publicar) | `requirements.txt` |
| WhiteNoise | 6.x | `requirements.txt` |
| PyMySQL + cryptography | 1.1 o superior + 42 o superior | `requirements.txt` |
| openpyxl | 3.1 | `requirements.txt` |
| python-dotenv | 1.x | `requirements.txt` |
| MySQL | 8.0 (8.0.46 en las pruebas) | Paquete `mysql-server` de Ubuntu 24.04 |
| Nginx | 1.24 | Paquete de Ubuntu 24.04 |
| SweetAlert2 y Bootstrap Icons | Servidos desde `static/vendor` (sin CDN) | Repositorio |

## 3. Dependencias

```bash
pip install -r requirements.txt        # ejecución (lo único que se instala en el servidor)
pip install -r requirements-dev.txt    # además: pruebas de interfaz (Playwright) y de estrés (Locust)
playwright install chromium            # navegador para las pruebas de interfaz
```

## 4. Variables de entorno (archivo `.env`)

Copie `.env.example` como `.env` y complete. Valores de **ejemplo** (los secretos se generan en cada instalación):

| Variable | Ejemplo | Para qué |
|---|---|---|
| `SGR_DEBUG` | `1` en local · `0` en AWS | Modo desarrollo (nunca 1 en un servidor público) |
| `SGR_SECRET_KEY` | *(generada)* | Clave de firma de Django: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `SGR_HOSTS` | `localhost,127.0.0.1` · en AWS `3.211.71.204,localhost,127.0.0.1` | Nombres con los que se puede entrar |
| `SGR_CSRF_ORIGENES` | en AWS `https://3.211.71.204` | Orígenes autorizados para enviar formularios |
| `SGR_HTTPS` | `1` con HTTPS | Cookies `Secure`, redirección a HTTPS y HSTS |
| `SGR_CLOUDFRONT` | `0` · `1` solo con CloudFront delante | Toma la IP del visitante desde `CloudFront-Viewer-Address` (alternativa D.2) |
| `SGR_DETRAS_DE_PROXY` | `1` en AWS | IP real detrás de Nginx |
| `SGR_DB_MOTOR` | `sqlite` · `mysql` | Motor de base de datos |
| `SGR_DB_NOMBRE`, `SGR_DB_USUARIO`, `SGR_DB_CLAVE`, `SGR_DB_HOST`, `SGR_DB_PUERTO` | `sgr_laserena`, `sgr`, *(generada)*, `127.0.0.1`, `3306` | Conexión a MySQL |
| `SGR_ARCHIVOS_DIR` | `/opt/sgr/archivos` | Evidencias y respaldos, fuera de la carpeta del código |
| `SGR_CACHE_DIR` | `/opt/sgr/cache` | Caché compartida entre procesos (límite por IP) |
| `SGR_EVIDENCIA_MAX_MB` | `2` | Tamaño máximo por archivo de evidencia |
| `SGR_API_TOKEN_HORAS` | `168` | Vigencia de la sesión de la app móvil (7 días) |
| `SGR_CUENTAS_DEMO` | `1` | Crea y muestra las cuentas de evaluación |
| `SGR_CLAVE_DEMO` | *(definida por el equipo, solo en el servidor)* | Contraseña de las cuentas de evaluación |
| `SGR_CLAVE_DEMO_VISIBLE` | `0` en AWS | Muestra los usuarios de evaluación en el acceso, pero no la contraseña |
| `SGR_CORREO_BACKEND`, `SGR_SMTP_*` | Bandeja de pruebas | Envío de los códigos de recuperación de contraseña |
| `SGR_FECHA_HOY` | `2026-11-04` | Solo para demostraciones: fija la fecha del sistema |

## 5. Configuración de la base de datos

- **SQLite** (opción A): no requiere instalación; el archivo `db.sqlite3` se crea al migrar.
- **MySQL 8** (opciones B y C): base `sgr_laserena` en `utf8mb4`, usuario `sgr` con permisos solo sobre esa base.
  El script `scripts/mysql_crear_bd.sql` la crea en local; en AWS la crea `deploy/instalar_ec2.sh` con una clave
  aleatoria que queda solo en `/opt/sgr/.env`.
- Esquema de referencia (36 tablas): `docs/bd/sgr_ev2_esquema_mysql.sql`; modelo y decisiones: `docs/bd/modelo_de_datos.md`.

## 6. Migraciones

```bash
python manage.py migrate                       # crea o actualiza las tablas
python manage.py makemigrations --check        # verifica que no falten migraciones (debe decir «No changes detected»)
```

En AWS las aplica `deploy/actualizar.sh` en cada publicación.

## 7. Datos de prueba

```bash
python manage.py sgr_inicializar               # permisos, roles, catálogos, cargos, ítems, período vigente y metas
python manage.py sgr_inicializar --demo        # además: cuentas, atenciones, actividades, cartas y evidencias de demostración
```

- Se puede ejecutar varias veces: no duplica datos.
- **Todos los datos de demostración son ficticios** (nombres, RUT, teléfonos, correos `@example.test`). Las 4
  fotografías de evidencia de demostración son ilustraciones sintéticas (`scripts/generar_fotos_demo.py`).
- La **base JJVV real** y la **matriz Excel real** son confidenciales: no se suben al repositorio ni se cargan en AWS.
- **Contraseña de las cuentas de evaluación:** en local es la de `CLAVE_DEMO` (`cuentas/inicial.py`) o la de
  `SGR_CLAVE_DEMO`. En AWS se define en `/opt/sgr/.env` y el equipo la entrega a la comisión; para cambiarla en
  cuentas que ya existen:

  ```bash
  sudo -u sgr /opt/sgr/venv/bin/python manage.py sgr_inicializar --demo --renovar-claves-demo
  ```

| Usuario | Perfil | Para revisar |
|---|---|---|
| `bcastillo` | Funcionario (Rural) | Registrar actividades, TUBO, subir evidencias (web y app) |
| `arojas` | Delegada (Rural y La Antena) | Validación, ausencias, felicitaciones, equipo |
| `emunoz` | Coordinadora | Períodos, metas, catálogos y **aprobación de evidencias** |
| `admin` | Superadministrador | Todo, usuarios, roles, auditoría |
| `lectura` | Consultor | Solo lectura |

---

## 8. Ejecución en ambiente local

### A. Instalación local rápida (SQLite)

**Linux o macOS**

```bash
git clone https://github.com/matias725/proyecto-integrado-.git sgr
cd sgr
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
echo "SGR_DEBUG=1" >> .env
python manage.py migrate
python manage.py sgr_inicializar --demo
python manage.py runserver
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/matias725/proyecto-integrado-.git sgr
cd sgr
py -m venv .venv
.venv\Scripts\Activate.ps1          # si lo bloquea: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env
Add-Content .env "SGR_DEBUG=1"
python manage.py migrate
python manage.py sgr_inicializar --demo
python manage.py runserver
```

Abra **http://127.0.0.1:8000** e ingrese con una de las cuentas de evaluación de la sección 7.
**Comprobación**: http://127.0.0.1:8000/salud/ debe responder `{"estado": "ok", ...}`.

Para que una demostración muestre siempre lo mismo (las reglas dependen del día): `echo "SGR_FECHA_HOY=2026-11-04" >> .env`.

### B. Instalación local con MySQL 8

1. Instale MySQL 8 (**Ubuntu**: `sudo apt install mysql-server`; **Windows**: MySQL Installer, opción «Server only»).
2. Cree la base y el usuario (cambie la clave en el archivo antes de ejecutarlo): `mysql -u root -p < scripts/mysql_crear_bd.sql`
3. En `.env`: `SGR_DB_MOTOR=mysql`, `SGR_DB_NOMBRE=sgr_laserena`, `SGR_DB_USUARIO=sgr`, `SGR_DB_CLAVE=la-clave-que-puso`, `SGR_DB_HOST=127.0.0.1`.
4. `python manage.py migrate && python manage.py sgr_inicializar --demo && python manage.py runserver`

Para ejecutar las pruebas contra MySQL, el usuario necesita permiso sobre la base de pruebas (línea comentada en
`scripts/mysql_crear_bd.sql`) y luego `python manage.py test pruebas`.

---

## 9. Despliegue en AWS

Arquitectura publicada:

```
Navegador / app móvil ──HTTPS (443)──> EC2 t3.small · Ubuntu 24.04 · IP elástica 3.211.71.204
                                       Nginx: TLS 1.2/1.3 con certificado de Let's Encrypt (renovación automática)
                                         │ HTTP local
                                         ▼
                                       Gunicorn (127.0.0.1:8000, 3 procesos) ──> Django ──> MySQL 8 (local)
                                                                                 └──> /opt/sgr/archivos (evidencias)
```

### C. Despliegue en AWS EC2

1. **Instancia**: EC2 Ubuntu 24.04, t3.small, disco 20 GB (en el Learner Lab, perfil `LabInstanceProfile` para usar SSM).
2. **Grupo de seguridad**: HTTP 80 y HTTPS 443 desde Internet; SSH 22 solo desde su IP (o EC2 Instance Connect).
3. **IP elástica** asociada a la instancia.
4. **Instalación** (por SSH):

   ```bash
   sudo apt update && sudo apt install -y git
   git clone https://github.com/matias725/proyecto-integrado-.git /tmp/sgr
   sudo bash /tmp/sgr/deploy/instalar_ec2.sh https://github.com/matias725/proyecto-integrado-.git
   ```

   El script instala dependencias y MySQL, crea la base con una clave aleatoria, escribe `/opt/sgr/.env` (permisos
   600), crea `/opt/sgr/archivos` y `/opt/sgr/cache`, migra, carga los datos y deja `nginx` y `sgr` en marcha.
5. **Base JJVV real** (opcional, confidencial; no se sube al repositorio):

   ```bash
   scp base_jjvv.xlsx ubuntu@IP:/tmp/
   cd /opt/sgr/app
   sudo -u sgr /opt/sgr/venv/bin/python manage.py sgr_importar_organizaciones /tmp/base_jjvv.xlsx --simular
   sudo -u sgr /opt/sgr/venv/bin/python manage.py sgr_importar_organizaciones /tmp/base_jjvv.xlsx
   rm /tmp/base_jjvv.xlsx
   ```

**Actualizar una instancia existente:** `sudo bash /opt/sgr/app/deploy/actualizar.sh` (baja el código, agrega
carpetas y variables nuevas si faltan, instala dependencias, migra, carga catálogos y metas, publica los estáticos,
reinicia y espera a que `/salud/` responda). Sin SSH, el mismo comando se envía con **AWS Systems Manager**
(`aws ssm send-command --document-name AWS-RunShellScript`) desde CloudShell.

**AWS Academy Learner Lab:** la instancia se detiene al terminar la sesión del laboratorio y se vuelve a encender al
iniciarlo; la IP elástica y el certificado se conservan (si el laboratorio estuvo apagado más de 6 días, el
certificado se renueva solo un minuto después de encender). Inicie el laboratorio unos minutos antes de una
presentación.

### D. HTTPS con Let's Encrypt (EV4)

El sistema se publica por HTTPS con un certificado **gratuito** de Let's Encrypt que Nginx usa en la propia
instancia. La app móvil lo necesita: Android e iPhone bloquean por defecto las conexiones sin cifrar. Como el
Learner Lab no tiene dominio propio, el certificado se emite para la **IP elástica** (Let's Encrypt también emite certificados para
direcciones IP).

1. **Abrir el puerto 443** en el grupo de seguridad de la instancia (en **AWS CloudShell**):

   ```bash
   aws ec2 authorize-security-group-ingress --group-id sg-XXXXXXXX \
     --ip-permissions 'IpProtocol=tcp,FromPort=443,ToPort=443,IpRanges=[{CidrIp=0.0.0.0/0,Description=HTTPS-SGR-EV4}]'
   ```

2. **Configurar HTTPS en la instancia** (por SSH o SSM). Ejecutarlo implica aceptar el
   [Acuerdo de Suscriptor de Let's Encrypt](https://letsencrypt.org/repository/); no se registra ningún correo:

   ```bash
   sudo bash /opt/sgr/app/deploy/configurar_https.sh 3.211.71.204      # o un dominio propio
   ```

   El script:
   - instala Certbot 5.4 o superior en `/opt/certbot` (el de `apt` no emite certificados para una IP);
   - valida la IP por el puerto 80 (`/.well-known/acme-challenge/`) y pide el certificado;
   - instala `deploy/nginx-sgr-https.conf` (TLS 1.2 y 1.3; HTTP redirige a HTTPS, salvo `/salud/` y la validación);
   - deja la renovación automática con `sgr-certificado.timer` (al encender la instancia y cada 4 horas);
   - activa `SGR_HTTPS=1`, agrega `https://IP` a `SGR_CSRF_ORIGENES` y reinicia (copia del `.env` anterior en
     `/opt/sgr/.env.antes-https`);
   - termina mostrando la salud por HTTPS, la redirección y la fecha de vencimiento.

   Es idempotente: si el certificado vigente no está por vencer, no pide otro.
3. **Comprobar** con el script de la sección 10 y la renovación con
   `sudo /opt/certbot/bin/certbot renew --dry-run` (simula contra el entorno de pruebas de Let's Encrypt).

| Detalle | Valor |
|---|---|
| Duración del certificado | **6 días** para una IP (perfil «shortlived», obligatorio para IP); 90 días con un dominio |
| Renovación | Automática cuando le quedan unos 3 días; Nginx se recarga solo |
| Costo | Ninguno (Let's Encrypt no cobra y no se agrega ningún servicio de AWS) |
| Al terminar el curso | Si se libera la IP elástica, revocar con `sudo /opt/certbot/bin/certbot revoke --cert-name 3.211.71.204` |

**D.2 Alternativa con Amazon CloudFront** (para una cuenta AWS sin las restricciones del Learner Lab). En el Learner
Lab **no está permitido**: el rol del laboratorio no puede crear distribuciones (`AccessDenied` en
`CreateDistribution`, comprobado el 10-12-2026). Con una cuenta normal, `deploy/crear_cloudfront.sh` (en CloudShell)
crea la distribución y `deploy/configurar_cloudfront.sh dXXXX.cloudfront.net` prepara la instancia
(`SGR_CLOUDFRONT=1`, Nginx con `deploy/nginx-sgr-cloudfront.conf`).

---

## 10. Verificación de funcionamiento

```bash
python scripts/verificar_despliegue.py https://3.211.71.204
# opcional, prueba también el inicio de sesión de la API (la contraseña en una variable, no en el comando):
SGR_CLAVE_VERIFICACION='…' python scripts/verificar_despliegue.py https://3.211.71.204 --usuario bcastillo
```

Solo usa Python (sin instalar nada) y revisa: `/salud/` con la base de datos, HTTP → HTTPS, certificado válido,
cabeceras de seguridad (CSP, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy, HSTS), cookies `Secure`,
pantallas internas que exigen sesión, sin `/admin/` ni carpeta pública de evidencias, y la API (exige token, rechaza
uno inventado, mensaje genérico ante credenciales erróneas, sesión y cierre). Termina con «N de N controles
aprobados»; la salida sirve como evidencia para el informe. La ejecución del 10-12-2026 contra AWS está en
`docs/pruebas/verificacion_aws_ev4.txt` (19 de 19).

Comprobaciones manuales mínimas:

1. Abrir la dirección HTTPS: aparece la pantalla de acceso con el candado del navegador.
2. Ingresar con `bcastillo`, abrir **Compromisos (TUBO)** y una actividad con su evidencia.
3. Ingresar con `emunoz`, elegir la Delegación Rural y abrir **Validación**: se ven las fotos de las evidencias.
4. Desde un teléfono, la app móvil inicia sesión contra `https://3.211.71.204/api/v1/`.

---

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `DisallowedHost` / «Bad Request (400)» | La IP o el dominio no está en `SGR_HOSTS` | Agréguelo en `.env` y reinicie (`configurar_https.sh` lo hace) |
| 403 «Formulario vencido» al enviar | Origen no autorizado para CSRF | Agregue `https://dominio` a `SGR_CSRF_ORIGENES` |
| El navegador no conecta por HTTPS | Puerto 443 cerrado en el grupo de seguridad, o la instancia está detenida | Abra el 443 (sección D) o inicie el laboratorio |
| «Certificado vencido» justo al encender | El laboratorio estuvo apagado más de 6 días | Espere un minuto (`sgr-certificado.timer` lo renueva) o ejecute `sudo /opt/certbot/bin/certbot renew` |
| Bucle de redirecciones | `SGR_HTTPS=1` sin la configuración de Nginx con HTTPS | Ejecute `configurar_https.sh` (Nginx avisa a Django que la visita llegó por HTTPS) |
| `certbot` falla al validar | El puerto 80 no llega a la instancia | El grupo de seguridad debe permitir HTTP 80 desde Internet |
| Página sin estilos en el servidor | No se ejecutó `collectstatic` | `python manage.py collectstatic --noinput` |
| `Access denied for user 'sgr'` | Clave de MySQL distinta a `.env` | Revise `SGR_DB_CLAVE` |
| `cryptography is required` | Falta la dependencia para MySQL 8 | `pip install -r requirements.txt` |
| «Demasiados intentos desde esta conexión» | Límite por IP (20 envíos en 15 min, acceso web y app) | Espere o ajuste `SGR_IP_MAX_INTENTOS` |
| El servicio no arranca | Error de configuración | `journalctl -u sgr -n 50` |
| Las evidencias desaparecen al actualizar | `SGR_ARCHIVOS_DIR` dentro de la carpeta del código | Use `/opt/sgr/archivos` (lo configura `actualizar.sh`) |
