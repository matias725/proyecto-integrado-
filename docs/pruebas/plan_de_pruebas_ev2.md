# Plan de pruebas · SGR La Serena · EV2

| | |
|---|---|
| Versión del sistema | `ev4-4.1.0` (entrega final: matriz SGR, correcciones de la EV2, tras la presentación y de la unidad 3, API de la app móvil, aprobación de la coordinación, HTTPS con Let's Encrypt e indicadores para la app) |
| Fecha de ejecución | 04-11-2026 (EV2) · 08-12-2026 (correcciones de la unidad 3) · 09-12-2026 (entrega final EV4) · 11-12-2026 (indicadores para la app, `ev4-4.1.0`) |
| Resultado | **336 de 336** pruebas aprobadas en SQLite (309 funcionales + 27 en navegador) · **309 de 309** contra MySQL 8.0 · **84 de 84** casos funcionales aprobados (incluye la revisión EV2, CF-66 a CF-71; las correcciones tras la presentación, CF-72 a CF-75; las de la unidad 3: tarjeta vencida, TUBO de cartas, paginador y columnas de vencidas, CF-76 a CF-80; y la entrega final: sesión de la app, evidencia desde la app y aprobación de la coordinación, CF-81 a CF-83; e indicadores para la app, CF-84) |
| Matriz con el detalle | [`matriz_pruebas_sgr_ev2.xlsx`](matriz_pruebas_sgr_ev2.xlsx) (hojas: Matriz funcional, Pruebas automatizadas, Estrés, Umbrales, Pendientes) |

---

## 1. Objetivo y alcance

Verificar que el SGR cumple el **nuevo requerimiento** de la Coordinación de Delegaciones (10 reglas de la matriz SGR) y que lo construido en la EV2 sigue funcionando: acceso, recuperación de clave, mantenedores, atenciones, permisos por rol y delegación.

**Dentro del alcance**: reglas de negocio con sus bordes, cálculo de la matriz contra el Excel trimestral, control de acceso por rol, delegación y objeto, seguridad de archivos y cabeceras, integridad de la base, importación de la base JJVV, interfaz en navegador real, rendimiento con volumen y carga concurrente.

**Fuera del alcance**: navegadores distintos de Chromium (revisión manual), envío SMTP real (se prueba con un backend en memoria), datos reales de la base JJVV (confidenciales; se prueba con un Excel equivalente).

---

## 2. Estrategia por nivel

| Nivel | Qué verifica | Herramienta | Dónde | Cantidad |
|---|---|---|---|---|
| Reglas y cálculo | Cada regla con su caso normal y su **borde** (7.º/8.º ingreso, lunes/martes, exactamente 120 %) | `django.test` | `pruebas/test_matriz.py` | 62 |
| Funcional de pantallas | Flujo completo por HTTP: formulario → servidor → base → respuesta | `django.test.Client` | `pruebas/*.py` | 309 en total |
| Permisos y acceso por objeto | 403 al salir del perfil, de la delegación o del dueño | `django.test.Client` | `test_permisos.py`, `test_matriz.py` | 30+ |
| Seguridad | CSP, cabeceras, límite por IP, archivos maliciosos, CSRF | `django.test.Client` | `test_seguridad.py`, `test_matriz.py`, `test_sistema.py` | 20+ |
| Interfaz | SweetAlert2, confirmaciones, doble clic, lista dependiente, medidores, arrastrar tarjetas en los TUBOs, paginador, **sin errores de CSP** | Playwright + Chromium | `pruebas_ui/test_interfaz.py` | 24 |
| Base de datos | Mismas pruebas sobre MySQL 8 (restricciones, columna generada, collation) | `SGR_DB_MOTOR=mysql` | `ejecucion_mysql8.txt` | 277 |
| Rendimiento con volumen | Consultas acotadas (sin N+1) y planes de ejecución con 60.000 actividades | `CaptureQueriesContext`, `EXPLAIN ANALYZE` | `PF-01`, `docs/bd/explain_mysql8.txt` | 1 + 5 consultas |
| Carga concurrente | 10 → 25 → 50 → 100 usuarios simultáneos | Locust + monitor de CPU/memoria | `pruebas_estres/`, `estres/aws/` | 4 etapas |

La fecha del sistema se fija en el **miércoles 04-11-2026** (`SGR_FECHA_HOY`) para que los bordes de semana y de período den siempre el mismo resultado.

---

## 3. Entorno

| Componente | Desarrollo y pruebas | Producción (AWS) |
|---|---|---|
| Sistema operativo | Ubuntu 24.04 | Ubuntu 24.04 (EC2 t3.small) |
| Python / Django | 3.13 / 5.2.19 | 3.12 / 5.2 |
| Base de datos | SQLite 3 y MySQL 8.0.46 | MySQL 8.0 |
| Navegador | Chromium (Playwright) | — |
| Datos | `sgr_inicializar --demo`: 6 delegaciones, 18 cuentas, 29 ítems, 8 cargos, 76 metas, 505 actividades, 12 organizaciones ficticias | Igual |

---

## 4. Criterios

| | Criterio |
|---|---|
| **Entrada** | Migraciones aplicadas sin cambios pendientes (`makemigrations --check`), datos de demostración cargados |
| **Aprobación de un caso** | Todas las pruebas automáticas que lo respaldan pasan |
| **Salida** | 100 % de casos funcionales aprobados; 0 fallas en SQLite y MySQL; 0 errores de JavaScript o CSP en el navegador; umbrales de estrés documentados |
| **Suspensión** | Una falla en acceso, permisos o cálculo detiene la entrega hasta corregirla |

---

## 5. Trazabilidad: requerimiento → casos → pruebas

| Regla del requerimiento | Caso | Pruebas automáticas | Bordes cubiertos |
|---|---|---|---|
| 1 · Si el solicitante es el delegado, no puntúa | CF-43 | RG-01, PM-04 | — |
| 2 · Nombre y teléfono obligatorios para puntuar | CF-44 | RG-02 a RG-05 | Sin nombre, sin teléfono, teléfono inválido, formatos +56 / fijo / móvil |
| 3 · Máximo 7 ingresos diarios | CF-45 | RG-06 a RG-08, PM-13 | **7.º aceptado, 8.º rechazado**, 7 ayer no bloquean hoy, doble envío no consume cupo (RG-15) |
| 4 · Cierre semanal el lunes | CF-46 | RG-09 a RG-12 | **Lunes 09-11 acepta el viernes 06-11; martes 10-11 lo rechaza**; fecha futura |
| 5 · Gestiones previas no puntúan | CF-47 | RG-13, RG-14, RG-17 | Pendiente que pasa a Realizado suma recién entonces |
| 6 · Alertas de registro para cumplir | CF-48 | PM-13 | Tope diario |
| 7 · Tope 120 % por ítem | CF-49 | PM-01 a PM-03 | **Exactamente 120 % no se marca como topado**; 222 % queda en 120 % |
| 8 · Felicitaciones con respaldo, solo el delegado | CF-50 | PV-09 a PV-11, PM-08, PM-09 | Sin respaldo, 4 felicitaciones (cuentan 3), total no negativo |
| 9 · Ausencias ajustan la meta | CF-51 | PM-06, PM-07, PV-07, PV-08 | Ausencia que empieza antes del período, superposición |
| 10 · Resultado de equipo | CF-52 | PM-10 a PM-12, UI-16 | Integrante sin metas no cuenta en el promedio |
| Excel trimestral: TUBO | CF-53 | PM-05 | 3 de 4 resueltas = 75 % |
| Excel trimestral: metas por cargo | CF-57 | PM-14, PM-15, PV-12 a PV-16 | Suma 100 %, un solo período abierto **también en la base** |
| Base JJVV | CF-59, CF-60 | PO-01 a PO-06 | Socios en texto, territorio vacío, repetidos, sin registro, reimportar verificadas |
| Seguridad transversal | CF-55, CF-58, CF-63, CF-64 | PV-04 a PV-06, PE-01 a PE-06, SG-01 a SG-09 | Archivo renombrado, `X-Forwarded-For` falso, otra delegación |
| Rendimiento | CF-62 | PF-01 | 10 vs 500 actividades: mismas consultas |
| Revisión EV2 · correcciones (`ev2-2.1.0`) | CF-66 a CF-68 | PI-30, PI-31, PT-20 a PT-28, PB-10 a PB-13, PR-23, PR-24 | Comuna fuera de la lista, atención cerrada que recibe notas, contraseña enviada a mano |
| Revisión EV2 · períodos más detallados | CF-69 | PN-01 a PN-05, UI-20 | Delegado ve solo sus delegaciones; fases «por comenzar» y «finalizado»; totales por estado y por mes cuadran |
| Revisión EV2 · tabla con filtros en Compromisos | CF-70 | PK-01 a PK-06, UI-19 | Fecha inválida ignorada, funcionario que pide a otro responsable, «sin sector», exportación con filtros |
| Revisión EV2 · hasta 3 encargados municipales y sector | CF-71 | PG-01 a PG-12, PO-02, UI-18 | Funcionario de otra delegación o repetido, sin delegación, cuarto encargado en la base, funcionario al que le quitan la delegación, funcionaria con dos delegaciones, sector ajeno |
| Tras la presentación · directiva vecinal | CF-72 | PJ-01 a PJ-04 | RUT nuevo, vecino en dos cargos, cargo vacío, dos personas en un cargo (base) |
| Tras la presentación · enviar atención a compromiso | CF-73 | PJ-05 a PJ-08, UI-21 | Doble clic, fecha pasada, atención cerrada o ajena, cupo diario |
| Tras la presentación · TUBO en tarjetas arrastrables | CF-74 | PJ-09, PW-01 a PW-06, UI-22 | Tarjeta ajena, período cerrado, mismo estado, sin sesión |
| Tras la presentación · trimestre visible | CF-75 | PJ-10 | Todos los perfiles |
| Unidad 3 · tarjeta vencida en el TUBO | CF-76 | PW-07, PW-08, UI-24 | Vencida ayer, vence hoy, vence en 7 días, lejana, realizada con fecha pasada, reabierta |
| Unidad 3 · TUBO de cartas (hoja TUBO CARTAS) | CF-77 | PY-01 a PY-11, UI-23 | Fecha futura, contacto inválido, actividad que termina antes de empezar, encargado u organización de otra delegación, porcentaje sin «No aplica», carta reabierta vencida, consulta, funcionario que elimina, otra delegación, sin sesión |
| Unidad 3 · paginador 10/20/50/100 | CF-78 | PH-01 a PH-03, UI-24 | Valor fuera de la lista (7, 100000, texto, negativo), búsqueda y filtros conservados |
| Unidad 3 · columna «Vencido» en el TUBO | CF-79 | PW-09 a PW-12, UI-25 | Solicitud a tiempo o que vence hoy (no entra), estado forzado por la URL o desde la ficha, alta directa como vencida, filtro «vencen en 7 días», tasa de resolución, demostración con la columna ya ocupada |
| Unidad 3 · columna «Vencida» en el TUBO de cartas | CF-80 | PY-12 a PY-15, UI-26 | Carta a tiempo o sin fecha de actividad (no entra), estado forzado por la URL o desde la ficha, alta como vencida, edición con la actividad movida al futuro, porcentajes con la vencida pendiente |
| EV4 · sesión de la app móvil (token) | CF-81 | AM-01 a AM-08 | Clave errónea vs cuenta inexistente, bloqueo, cuenta inactiva, token inventado, vencido, cerrado o de cuenta desactivada, cookie de la web en la API, sexta sesión, JSON mal formado, método no permitido, límite por IP detrás de CloudFront |
| EV4 · evidencia desde la app y corrección | CF-82 | AM-09 a AM-12, AM-14, AM-16, AM-17, AC-03 | Compromiso ajeno (404), otro formato, contenido falso, más de 2 MB, período cerrado, «Vencido» a tiempo, mismo estado, nueva foto tras un rechazo |
| EV4 · aprobación de la coordinación (web y app) | CF-83 | AM-13, AM-15, AC-01, AC-02, AC-04, AC-05, UI-27 | Aprobar lo propio, cuenta de consulta, rechazo sin motivo, doble decisión, PDF en la vista previa, evidencia fuera de alcance, contraseña de demostración oculta |
| EV4 · indicadores para la app (cumplimiento, puntaje, sin foto) | CF-84 | AM-18, AM-19 | Funcionario sin equipo, delegada sin metas propias pero con equipo, una sola delegación con `?delegacion`, compromiso que no suma, cerrado sin foto (no cuenta), filtro desconocido (se ignora) |

Los casos CF-01 a CF-42 (acceso, recuperación, mantenedores, atenciones, permisos, interfaz) se mantienen de la primera parte de la EV2 y siguen aprobados. Las pruebas de las correcciones tras la presentación pasaron a tener el prefijo PJ (antes PD, PC, PT y PQ, que ya identificaban otras pruebas y la matriz no podía distinguir).

---

## 6. Ejecución

```bash
python manage.py test pruebas                       # funcionales
python manage.py test pruebas_ui                    # navegador
SGR_DB_MOTOR=mysql python manage.py test pruebas    # contra MySQL 8
python scripts/generar_matriz_pruebas.py --ui       # ejecuta todo y rehace la matriz Excel
```

Evidencias:

- Capturas de las pruebas de interfaz: [`evidencias/`](evidencias/) (UI-01 a UI-27).
- Salida completa contra MySQL: [`ejecucion_mysql8.txt`](ejecucion_mysql8.txt).
- Planes de ejecución: [`../bd/explain_mysql8_antes_de_optimizar.txt`](../bd/explain_mysql8_antes_de_optimizar.txt) y [`../bd/explain_mysql8.txt`](../bd/explain_mysql8.txt).
- Estrés en AWS: [`estres/aws/`](estres/aws/).

---

## 7. Resultados obtenidos vs esperados

### 7.1 Resumen

| Indicador | Esperado | Obtenido | Estado |
|---|---|---|---|
| Casos funcionales aprobados | 100 % | 84 de 84 | Cumple |
| Pruebas automáticas (SQLite) | 0 fallas | 336 de 336 | Cumple |
| Pruebas automáticas (MySQL 8) | 0 fallas | 309 de 309 | Cumple |
| Errores de JavaScript o CSP en el navegador | 0 | 0 en 27 pruebas | Cumple |
| Consultas del tablero al crecer el volumen | Constantes | Iguales con 10 y 500 actividades | Cumple |
| Consulta más lenta de la matriz con 60.000 actividades | ≤ 10 ms | 2,1 ms (avance por ítem) | Cumple tras optimizar |
| Tasa de errores bajo carga (AWS, 100 usuarios) | < 1 % | 0 % | Cumple |
| Latencia p95 de páginas bajo carga | ≤ 800 ms | 320 ms con 10 usuarios; 3,7 s con 25 | Cumple hasta ~10-25 usuarios |

### 7.1.1 Pruebas exitosas, fallidas y no ejecutadas (entrega final)

| Resultado | Cantidad | Detalle |
|---|---|---|
| **Exitosas** | 336 automáticas (309 funcionales + 27 en navegador) · 84 casos funcionales | Última ejecución completa: 11-12-2026, SQLite; las 309 funcionales también en MySQL 8.0.46 (`ejecucion_mysql8.txt`) |
| **Fallidas** | 0 en la última ejecución | Las que fallaron durante el desarrollo están en la tabla 7.2 con su causa, corrección y re-ejecución |
| **No ejecutadas** | Pruebas de la app móvil · app en iPhone · estrés con la versión EV4 | La app la desarrolla otro integrante (su checklist de pruebas está en `docs/movil/notas_app_movil.md`, sección 7); iPhone queda para después; la prueba de estrés vigente es la de la EV2 (sección 7.4): la EV4 no cambió las consultas de las pantallas medidas |
| **Verificación del sistema publicado** | 19 de 19 controles (10-12-2026) | `python scripts/verificar_despliegue.py https://3.211.71.204` desde AWS CloudShell (funcionamiento y OWASP Top 10); salida en `docs/pruebas/verificacion_aws_ev4.txt` |

### 7.2 Diferencias encontradas durante las pruebas y su causa

Cada diferencia entre lo esperado y lo obtenido se analizó y se corrigió o se documentó.

| # | Esperado | Obtenido al probar | Causa | Acción |
|---|---|---|---|---|
| 1 | La base impide un segundo período abierto | En MySQL se podía (en SQLite no) | MySQL no admite índices únicos **parciales**; Django lo advierte (W036) y omite la restricción | Columna generada `marca_abierto` con índice único, válida en ambos motores. Prueba nueva PV-16 |
| 2 | La bandeja de validación responde en pocos ms con mucho volumen | 13,0 ms y ordenamiento en memoria de 12.236 filas | El índice no incluía el orden (`fecha DESC, id DESC`) | Índice `(delegacion, validacion, fecha DESC, id DESC)`: **0,5 ms**, sin ordenar |
| 3 | El avance por ítem usa su índice | Leía 4.004 filas completas (13,7 ms) | El optimizador prefería otro índice y debía ir a la tabla por `puntua` y `validacion` | Índice cubriente: **2,1 ms**, sin leer la tabla |
| 4 | El delegado ve una ficha con datos al abrir el tablero | Mostraba su propia ficha, vacía | El cargo Delegado no tiene metas en la matriz | Sin elección, abre la primera ficha del equipo con metas |
| 5 | Las pruebas de interfaz pasan con la CSP activa | 2 pruebas fallaron | Las esperas de Playwright evaluaban texto con `eval()`, que la CSP bloquea (la aplicación no lo usa) | Esperas consultadas desde Python. Confirma que la CSP bloquea código evaluado |
| 6 | UI-06 estable | Fallaba de forma intermitente | La prueba leía la lista dependiente antes de terminar de recargarse | Espera a que la lista tenga exactamente las opciones del nuevo tipo |
| 7 | Una prueba que cambia de usuario actúa como el segundo | Seguía con la sesión del primero | El acceso redirige sin volver a autenticar si ya hay sesión | La utilidad de pruebas cierra la sesión antes de entrar |
| 8 | Editar un usuario conserva su cargo | El cargo quedaba vacío y la persona salía de la matriz | El formulario no dibujaba el campo «cargo» y Django lo guardaba vacío | Se dibuja el campo. Prueba PB-13 (`ev2-2.1.0`) |
| 9 | La ficha de una organización se abre | **Error 500** en toda organización con fecha de constitución | La ficha común formateaba toda fecha con hora (`H:i`), y Django no admite hora en un `date` | Filtro `fecha_ficha` (con hora solo para fecha-hora). Prueba PG-06 (`ev2-2.2.0`) |
| 10 | Alfalfares queda en su delegación | Se asignaba a Rural como «territorio inferido» | La base JJVV trae «ALFALFARES» en la columna de delegación, pero la matriz lo lista como sector de La Antena | Se importa como sector Alfalfares de La Antena. Prueba PO-02 (`ev2-2.2.0`) |
| 11 | La tarjeta vencida se distingue en el TUBO | En «En proceso» la vencida tenía el mismo borde amarillo que las demás, y en «Pendiente» todas tenían borde rojo | La regla CSS del color de la columna tenía la misma especificidad que la de vencida y, por estar después, la anulaba | Regla de vencida más específica (fondo y borde rojos) y marca con los días de atraso. Pruebas PW-07 y UI-24 (`ev3-3.0.0`) |
| 12 | UI-07 pasa con el formulario de atención nuevo | Fallaba: el localizador encontraba dos botones de envío | El PR de «Enviar a compromiso» agregó «Guardar y enviar a compromiso» | UI-07 usa el botón por su nombre; UI-21 prueba el botón nuevo |
| 13 | El arrastre en la prueba de interfaz toma la tarjeta indicada | Con columnas largas movía otra tarjeta o ninguna | Para soltar en el centro de una columna larga, el navegador desplazaba la página con el botón apretado | Se suelta sobre el encabezado de la columna con la ventana agrandada durante el arrastre (utilidad `arrastrar`) |
| 14 | UI-25 confirma que la opción «Vencido» está deshabilitada para una tarjeta a tiempo | La prueba decía que no lo estaba | El HTML sí traía `disabled`, pero `is_disabled()` de Playwright no lo considera en un `<option>` | La prueba lee la propiedad `disabled` del elemento. La regla también la valida el servidor (PW-10) |
| 15 | Con 5 columnas, cada tarjeta queda dentro de su columna | En el TUBO de cartas las tarjetas vencidas se montaban sobre la columna vecina | La marca «Vencida · actividad hace N días» no se partía en líneas y la tarjeta tomaba su ancho | En tableros de 5 columnas la marca se parte en dos líneas y la tarjeta puede achicarse. Revisado en la captura de UI-26 (`ev3-3.2.0`) |
| 16 | UI-27 · la bandeja de la coordinación muestra las fotos de evidencia | Una foto no cargaba y el servidor de pruebas registraba «bad parameter or other API misuse» | El navegador pide las miniaturas en paralelo y el servidor de pruebas, con SQLite en memoria, comparte una sola conexión entre hilos | Las pruebas de interfaz usan un servidor que atiende una petición a la vez (`ServidorSecuencial`). En AWS (MySQL y Gunicorn) cada petición tiene su conexión; la bandeja publicada se revisó con varias fotos (`ev4-4.0.0`) |
| 17 | AM-07 · el límite por IP detrás de CloudFront cuenta a cada visitante por separado | Con la regla anterior, todos los visitantes que pasaran por el mismo borde de CloudFront compartirían el conteo (la última IP de X-Forwarded-For es la del borde) | Detrás de CloudFront la IP del visitante llega en `CloudFront-Viewer-Address` | `ip_cliente` usa ese encabezado cuando `SGR_CLOUDFRONT=1`; probado con dos visitantes por el mismo borde (`ev4-4.0.0`) |
| 18 | Publicación con HTTPS en AWS (entrega final) | La creación de la distribución de CloudFront falló con `AccessDenied` en `CreateDistribution` | El rol del AWS Academy Learner Lab no permite usar CloudFront (tampoco listar sus políticas) | HTTPS en la propia instancia con un certificado gratuito de Let's Encrypt para la IP elástica (`deploy/configurar_https.sh`, renovación automática); verificado el 10-12-2026: 19 de 19 controles, CSRF por HTTPS y `certbot renew --dry-run` correctos |

### 7.3 Diferencias entre el requerimiento y el Excel trimestral

El correo del requerimiento y la matriz Excel no coinciden en algunos valores. El sistema adopta uno y lo deja **configurable por período**, para no tener que cambiar código si la coordinación decide otro.

| Tema | Requerimiento (correo) | Excel trimestral | Adoptado | Dónde se cambia |
|---|---|---|---|---|
| Tope de sobrecumplimiento | 120 % por ítem | 150 % | 120 % por ítem y 150 % del total | Períodos → tope por ítem y tope total |
| Descuento por reclamo | — | −0,3 en hojas por cargo, −0,2 en RECLAMOS | 20 % | Períodos → descuento por reclamo |
| Ponderadores de «Planificación y control» | — | Suman 85 % | Se completa con «Informe a la jefatura» 15 % | Metas y ponderaciones |
| Meta de emergencias | — | 0 (división por cero) | 2 | Metas y ponderaciones |
| Base JJVV | — | 22 sin territorio, 8 con socios en texto, 108 fechas en texto, 1 repetida | Se importan con observación y quedan «por verificar» | Organizaciones |
| Territorio de las actividades | — | Columna «TERRITORIO» del TUBO con lista de sectores por delegación (Las Compañías: Latorre, Rukalaf, Toqui, Zorrilla; La Antena: Alfalfares, Antena, Ceres, La Florida) | Catálogo de sectores por delegación; las otras 4 delegaciones parten con sectores referenciales a confirmar | Configuración → Sectores del territorio |
| Alfalfares | — | Sector de La Antena en el TUBO; la base JJVV lo trae como si fuera delegación | Sector Alfalfares de La Antena | Importación de la base JJVV |

### 7.4 Carga concurrente (AWS EC2 t3.small)

| Usuarios | Solicitudes | p95 | Errores | CPU |
|---|---|---|---|---|
| 10 | 478 | 320 ms | 0 % | 13 % |
| 25 | 1.100 | 3,7 s | 0 % | 31 % |
| 50 | 1.670 | 5,6 s | 0 % | 59 % |
| 100 | 1.216 | 38 s | 0 % | 93 % |

Sin errores en ninguna etapa y recuperación inmediata. La degradación viene de los **inicios de sesión simultáneos** (hash PBKDF2, intensivo en CPU); ya dentro, las páginas responden en ~160-220 ms. La carga real esperada (≈ 40 funcionarios en 6 delegaciones, que no ingresan todos en el mismo segundo) queda dentro de lo que soporta la instancia.

---

## 8. Recomendaciones

1. **Repetir la prueba de estrés en AWS con la matriz** tras publicar esta versión, agregando el registro de actividades al escenario de Locust.
2. **Instancia con 2 vCPU o más** (t3.medium) si se suman más delegaciones, o dos instancias tras un balanceador: el cuello de botella medido es la CPU en los inicios de sesión.
3. **HTTPS con dominio propio** (Let's Encrypt): la configuración está lista (`SGR_HTTPS=1`).
4. **Confirmar con la coordinación** los valores de la tabla 7.3 (tope, descuento, ponderadores); se cambian por período sin tocar código.
5. **Verificar las organizaciones con observaciones** de la base JJVV (las que quedan «por verificar») con cada delegación antes de usarlas en informes.
6. **Integración continua**: ejecutar `python manage.py test pruebas` y `pip-audit` en GitHub Actions en cada PR.
7. **Respaldo diario** de la base y de `/opt/sgr/archivos` (comandos en el manual técnico).
8. **Probar en Firefox y Safari** antes de la puesta en marcha (hoy se prueba en Chromium).
9. **Confirmar los sectores** de Centro, Avenida del Mar, La Pampa y Rural con cada delegación: hoy son referenciales (solo Las Compañías y La Antena vienen de la matriz). Se editan en «Sectores del territorio» sin tocar código.
10. **Asignar encargados** a las organizaciones importadas desde la base JJVV, que llegan sin encargados: el listado muestra «Sin asignar» o «2 de 3» para ubicarlas.
