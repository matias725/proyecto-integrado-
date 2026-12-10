# Seguridad · matriz OWASP Top 10 (2021)

Cada riesgo del OWASP Top 10 con el control implementado en el SGR, dónde está en el código y la prueba automática que lo verifica. Las pruebas se ejecutan con `python manage.py test pruebas pruebas_ui`. Al final están los **controles evaluados en el sistema publicado** y sus resultados (EV4).

| # | Riesgo | Control en el SGR | Código | Pruebas |
|---|---|---|---|---|
| A01 | **Control de acceso roto** | **API de la app (EV4):** el mismo permiso por módulo y acción, el mismo alcance por delegación y por responsable; un compromiso ajeno responde 404 (no confirma que exista) y queda en auditoría; solo el responsable sube evidencias; nadie aprueba lo propio. Permiso por módulo y acción en cada vista (`permiso_requerido`). Alcance por delegación validado en el servidor en cada petición. **Acceso por objeto**: un funcionario solo abre, edita o adjunta a sus propias actividades; un delegado solo las de sus delegaciones. Nadie valida lo propio. Los campos responsable, delegación y día de ingreso los asigna el servidor. Los accesos denegados responden 403 y quedan en auditoría. Las evidencias no se publican en una carpeta abierta: se entregan tras validar el alcance. | `cuentas/permisos.py`, `cuentas/middleware.py`, `gestion/views.py` (`obtener_actividad`, `actividades_visibles`), `gestion/servicios.py`, `api/views.py` | PP-xx, PD-xx, PV-02 a PV-07, PV-11, PV-15, PE-05, PE-06, RG-16, AM-09, AM-10, AM-12, AM-15, AC-01, AC-02 |
| A02 | **Fallas criptográficas** | **HTTPS en AWS (EV4)**: Nginx con certificado de Let's Encrypt para la IP elástica, solo TLS 1.2 y 1.3, renovación automática; HTTP redirige a HTTPS, cookies `Secure`, HSTS. Contraseñas con PBKDF2-SHA256 (Django, 1.000.000 iteraciones). Códigos de recuperación y **tokens de la app** guardados solo como hash SHA-256, nunca en claro. Secretos (clave de Django, base de datos, **contraseña de las cuentas de demostración**) solo en el `.env` del servidor. | `sgr/settings.py`, `cuentas/models.py` (`CodigoRecuperacion.codigo_hash`), `api/models.py` (`TokenApp.huella`), `deploy/configurar_https.sh`, `deploy/nginx-sgr-https.conf` | PR-xx, AM-02, AC-05, `scripts/verificar_despliegue.py` |
| A03 | **Inyección** | Todas las consultas con el ORM de Django (parámetros enlazados, sin SQL concatenado). Plantillas con escape automático; los mensajes a SweetAlert2 viajan como JSON y se insertan con `textContent` o escapados. **Content-Security-Policy** sin `unsafe-inline` ni `unsafe-eval`: aunque se colara un `<script>`, el navegador no lo ejecutaría. | `core/seguridad.py`, `static/js/sgr.js` (`escapar`) | PS-05, SG-01, SG-03, UI-15, UI-16 |
| A04 | **Diseño inseguro** | Las reglas del negocio se validan en el servidor, no en el navegador: cupo diario (con bloqueo de fila para envíos simultáneos), cierre semanal, felicitaciones solo con respaldo y solo por el delegado, ausencias solo por el delegado, un único período abierto (también en la base), metas que no superan 100 %. Token de envío único contra el doble envío. | `gestion/reglas.py`, `gestion/forms.py`, `gestion/models.py` | RG-01 a RG-17, PV-08 a PV-16 |
| A05 | **Configuración insegura** | `DEBUG` apagado por defecto. Cabeceras: CSP estricta, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Permissions-Policy` (sin cámara, micrófono, ubicación ni pagos), `Cross-Origin-Opener-Policy`. `Cache-Control: no-store` en páginas con sesión (equipos compartidos en las delegaciones). Páginas de error propias sin trazas. | `sgr/settings.py`, `core/seguridad.py`, `templates/403.html`, `404.html`, `500.html` | SG-01, SG-02, PX-02 a PX-04 |
| A06 | **Componentes vulnerables** | Dependencias fijadas por rango en `requirements.txt` (Django 5.2 LTS, con soporte de seguridad hasta abril de 2028). Bibliotecas del navegador servidas localmente (`static/vendor`), sin CDN de terceros. Recomendación: `pip-audit` en cada entrega. | `requirements.txt` | — (revisión manual) |
| A07 | **Fallas de identificación y autenticación** | **App móvil (EV4):** el inicio de sesión de la API usa las mismas reglas (mensaje genérico, bloqueo de cuenta, límite por IP con respuesta JSON); el token vence a los 7 días, se cierra al cerrar sesión o al cambiar la contraseña, deja de servir si la cuenta o el rol se desactivan, y cada cuenta tiene a lo más 5 sesiones de app abiertas; la cookie de la web no sirve en la API (por eso no hay riesgo de CSRF). El límite por IP usa la IP del visitante (la que agrega Nginx; con CloudFront delante, la de `CloudFront-Viewer-Address` y no la del borde compartido). Acceso con usuario o correo y mensaje genérico (no revela si la cuenta existe). Bloqueo temporal de la **cuenta** tras 5 intentos fallidos. **Límite por IP** (20 envíos cada 15 min en acceso y recuperación) que frena a quien prueba muchas cuentas desde un mismo equipo; detrás de Nginx se usa la IP que agrega Nginx, no la que inventa el cliente. Código de recuperación de 6 dígitos que vence en 10 min, con máximo de intentos y de códigos por hora. Contraseñas con largo y complejidad mínimos. Sesión que se renueva al ingresar. | `cuentas/forms.py`, `cuentas/models.py`, `core/seguridad.py`, `api/autenticacion.py`, `api/models.py` | PA-xx, PR-xx, SG-04 a SG-09, AM-02 a AM-07 |
| A08 | **Integridad de software y datos** | Archivos subidos (web y **app**) validados por **contenido** (firma de bytes) además de la extensión, con tamaño máximo y nombre aleatorio (evita sobrescribir o recorrer rutas); la vista previa solo muestra JPG y PNG y el resto se descarga. CSRF en todos los formularios. La importación de la base JJVV no pisa organizaciones ya verificadas y tiene modo `--simular`. | `gestion/forms.py` (`validar_archivo`), `gestion/importacion.py`, `gestion/servicios.py` | PE-01 a PE-04, PO-03, PO-04, PX-06, AM-11, AM-12, AC-02 |
| A09 | **Fallas de registro y monitoreo** | Auditoría de ingresos, salidas, intentos fallidos, bloqueos, creación, edición, eliminación, exportaciones, validaciones y **accesos denegados**, con usuario, delegación e IP. Nunca guarda contraseñas ni códigos. Consulta y exportación solo para perfiles autorizados. | `core/models.py` (`registrar`), `core/vistas_sistema.py` | PU-xx |
| A10 | **Falsificación de solicitudes del lado del servidor (SSRF)** | El sistema no descarga URLs indicadas por el usuario. El único servicio externo es el correo SMTP configurado por el administrador. | — | No aplica |

## Datos personales (Ley 19.628 y Ley 21.719)

- El repositorio es público: **ningún dato real** se sube. La base JJVV entregada (marcada como confidencial) se importa en el servidor con `sgr_importar_organizaciones`; en el repositorio solo hay datos ficticios (`@example.test`).
- Las evidencias pueden contener datos de vecinos: se guardan fuera de la carpeta pública y se descargan solo con permiso sobre la actividad (también desde la app, con token).
- La API de la app **no entrega nombres ni teléfonos de vecinos**: la app no los necesita para su función (minimización de datos).
- El teléfono y nombre del usuario se piden porque la regla 2 los exige para validar; no se piden otros datos.

## Pendientes conocidos

| Pendiente | Riesgo | Mitigación propuesta |
|---|---|---|
| ~~HTTPS en la instancia de evaluación~~ | Resuelto en la EV4 con Let's Encrypt en la instancia (CloudFront no está permitido en el Learner Lab) | El certificado para la IP dura 6 días: si la renovación automática fallara, el sitio mostraría un certificado vencido. `sgr-certificado.timer` revisa al encender y cada 4 horas; `certbot renew --dry-run` lo comprueba |
| Dominio propio | Una dirección IP no identifica al municipio ante el usuario | Dominio municipal con su certificado (Let's Encrypt de 90 días o AWS Certificate Manager con CloudFront o un balanceador) |
| Segundo factor para administradores | Robo de contraseña del superadministrador | TOTP para el rol Superadministrador |
| `pip-audit` automático | Una dependencia con vulnerabilidad publicada pasa inadvertida | Agregarlo a un flujo de GitHub Actions |
| Antivirus de archivos | Un PDF válido podría contener contenido malicioso | ClamAV en el servidor antes de aceptar la evidencia |

## Controles evaluados en el sistema publicado (EV4)

Pruebas básicas basadas en OWASP Top 10, ejecutadas contra la versión publicada en AWS con
`python scripts/verificar_despliegue.py https://3.211.71.204` (con `--usuario bcastillo` prueba también la sesión de la
API; la contraseña se pasa en la variable `SGR_CLAVE_VERIFICACION`, nunca en el comando). Resultado esperado: todos
«OK». **Ejecución del 10-12-2026 desde AWS CloudShell: 19 de 19 controles aprobados**
(`docs/pruebas/verificacion_aws_ev4.txt`). Además se comprobó por HTTPS que el formulario de acceso exige el token
CSRF (sin token: 403; con token: 200) y que la renovación del certificado funciona (`certbot renew --dry-run`).

| Control evaluado | OWASP | Cómo se prueba | Resultado esperado |
|---|---|---|---|
| HTTP redirige a HTTPS y el certificado es válido | A02 | Petición por `http://` y conexión TLS verificada | 301 a `https://` · certificado aceptado |
| HSTS y cookies `Secure` | A02 / A07 | Encabezados de la pantalla de acceso | `Strict-Transport-Security` presente · cookies `Secure` |
| Content-Security-Policy sin `unsafe-inline` | A03 / A05 | Encabezado CSP | `default-src 'self'`, sin `unsafe-inline` |
| `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` | A05 | Encabezados | `DENY`, `nosniff`, `same-origin`, `camera=()` |
| Sin trazas ni versión del framework a la vista | A05 | Contenido de la página | Sin «Traceback» ni «Django» |
| Pantallas internas exigen sesión | A01 | `GET /inicio/` sin sesión | 302 al acceso |
| Sin panel `/admin/` ni carpeta pública de evidencias | A01 / A05 | `GET /admin/`, `GET /archivos/` | 404 |
| La API exige token y rechaza uno inventado | A01 / A07 | `GET /api/v1/compromisos/` sin token y con token falso | 401 |
| Mensaje genérico ante credenciales erróneas | A07 | `POST /api/v1/sesion/` con cuenta inexistente | 401 genérico (o 429 si se superó el límite) |
| Sesión de la app: entra, ve solo lo suyo y cerrar sesión invalida el token | A01 / A07 | Inicio de sesión, lista y `DELETE /sesion/` | 200, 200 y luego 401 |

Las mismas reglas están cubiertas por las pruebas automáticas (AM, AC, SG, PP, PD, PE): ver la tabla de arriba y
`docs/pruebas/plan_de_pruebas_ev2.md`.
