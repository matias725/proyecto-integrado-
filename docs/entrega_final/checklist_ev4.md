# Entrega final (EV4) · instrucciones del profesor y estado

Resumen de las indicaciones del docente para el cierre del proyecto SGR (correo del 03-12-2026), con lo que le toca a
cada parte del equipo y dónde está el material en el repositorio. Este archivo se actualiza a medida que se avanza.

| Dato | Valor |
|---|---|
| Presentación final | **Lunes 14-12-2026**, horario de clases · **grupo 4, 8:51** · vestimenta semiformal, todos asisten |
| Tiempo | **10 minutos de exposición + 5 de preguntas**, estrictos y no intercambiables |
| Requisito para que la entrega sea válida | La versión final **desplegada y operativa en AWS** |
| Entregar ese día (versión definitiva) | Informe final (PDF) · documentación técnica actualizada · manual de usuario · manual de configuración e instalación |
| Presentación especial (tentativa) | Lunes 21-12-2026 ante autoridades municipales, para los proyectos mejor evaluados |

## Reparto del trabajo

| Parte | Responsable | Contenido |
|---|---|---|
| **Sistema y AWS** | equipo de sistema y AWS | Aplicación web, API para la app, base de datos, despliegue en AWS con HTTPS, pruebas automáticas y documentación técnica del repositorio |
| **Informe y presentación** | compañero a cargo del informe | Informe final en PDF y diapositivas; usa el material del repositorio que se indica abajo |
| **App móvil** | compañero a cargo de la app | App Android, iPhone y tablet en [`movil/`](../../movil/README.md), según [`docs/movil/notas_app_movil.md`](../movil/notas_app_movil.md); pruebas en [`docs/movil/pruebas_app_movil.md`](../movil/pruebas_app_movil.md) |

---

## 1. Presentación (10 minutos)

Orientada a personas que no conocen el código. Material sugerido del repositorio:

| Punto pedido | Material | Estado |
|---|---|---|
| 1. Problema municipal | `README.md` (introducción), `docs/defensa/guia_de_preguntas.md` | Material listo |
| 2. Solución, usuarios y beneficios | `README.md` (módulos y perfiles), `docs/manuales/manual_de_usuario.md` (perfiles) | Material listo |
| 3. Demostración en vivo **en AWS**: quién hace cada acción, registro y seguimiento de un compromiso, resultados y métricas, dashboard y flujos de seguimiento, **app móvil: carga de evidencia y aprobación del coordinador** (app o web) | Guion de la sección 4 de este archivo y `docs/movil/notas_app_movil.md` (sección 6) | Web, API y app listas ([`movil/`](../../movil/README.md)) · falta probarla en el teléfono |
| 4. Resultados y estado: operativo, parcial, pendiente | Sección 5 de este archivo; `docs/pruebas/plan_de_pruebas_ev2.md` | Material listo |
| 5. Cierre: procesos que facilita y decisiones que apoya | `docs/defensa/guia_de_preguntas.md` | Material listo |

Evitar recorrer mantenedores que no aporten al caso presentado. Todos deben hablar y estar listos para preguntas.

## 2. Informe final (PDF) · dónde está cada sección

| Sección pedida | Material en el repositorio |
|---|---|
| 1. Portada e índice (proyecto, asignatura, sección, integrantes, docente, fecha) | Lo arma el informe |
| 2. Resumen ejecutivo | `README.md` |
| 3. Requerimientos y funcionalidades (completo / parcial / pendiente) | Sección 5 de este archivo; `docs/pruebas/plan_de_pruebas_ev2.md` (trazabilidad) |
| 4. Diseño de interfaces: navegación, identidad visual, validaciones, distintos dispositivos | `docs/manuales/capturas/`, `docs/pruebas/evidencias/` (UI-01 a UI-27; UI-14 en pantalla de teléfono) |
| 5. Documentación técnica: arquitectura, diagramas de requerimientos, casos de uso (general y fichas), clases, modelo E-R, reglas de negocio, normalización y optimización | `docs/manuales/manual_tecnico.md`, `docs/bd/modelo_de_datos.md`, `docs/bd/explain_mysql8*.txt`, diagramas entregados en evaluaciones anteriores |
| 6. Seguridad: autenticación, recuperación de contraseña, roles y permisos, restricción por delegación, validaciones en servidor, protección de datos y archivos | `docs/seguridad/owasp_top10.md` |
| 7. Trabajo colaborativo: commits, ramas, pull requests, registro de tareas | GitHub: historial de commits, ramas `ev2/…`, `ev3/…`, `ev4/…` y pull requests #1 a #6; `CONTRIBUTING.md` |
| 8. Manual de usuario por perfil, con capturas de la versión final | `docs/manuales/manual_de_usuario.md` |
| 9. Manual de configuración e instalación (requisitos, versiones, dependencias, variables de ejemplo, BD, migraciones, datos de prueba, local, AWS, verificación; URL **sin contraseñas**) | `docs/instalacion.md` |
| 10. Plan y resultados de pruebas (diseñadas y ejecutadas, esperado y obtenido, evidencias, problemas y correcciones, re-ejecución; exitosas / fallidas / no ejecutadas; **OWASP Top 10**) | `docs/pruebas/plan_de_pruebas_ev2.md`, `docs/pruebas/matriz_pruebas_sgr_ev2.xlsx`, `docs/pruebas/ejecucion_mysql8.txt`, `docs/pruebas/estres/`, `docs/seguridad/owasp_top10.md`, salida de `scripts/verificar_despliegue.py` |
| 11. Conclusiones y recomendaciones | Sección 5 de este archivo (limitaciones y mejoras) |
| 12. Anexos: matriz de trazabilidad, bitácora de pruebas, evidencias, enlace al repositorio | `docs/pruebas/matriz_pruebas_sgr_ev2.xlsx`, `docs/pruebas/evidencias/`, https://github.com/matias725/proyecto-integrado- |

## 3. Datos para la demostración

| Indicación | Cómo queda en el sistema |
|---|---|
| Datos sintéticos pero representativos de un municipio real | Cuentas, organizaciones, actividades, cartas y evidencias de demostración son **ficticias**; la base JJVV real y la matriz Excel real **no** se cargan en AWS |
| Nombres verosímiles (como «Camila Rojas») | Cuentas como Bruno Castillo Peña, Camila Vega Soto, Ana Rojas Miranda, Elena Muñoz Tapia |
| Objetivos coherentes (como «80 atenciones telefónicas en el trimestre») | Metas por cargo e ítem del Excel de la matriz, por ejemplo «Atención de usuario teléfono y presencial» con su meta trimestral |
| Sin textos de prueba sin sentido en nombres, metas, actividades o **evidencias** | Las evidencias de demostración son 4 fotografías sintéticas con sentido (operativo de limpieza, taller, desmalezado, alumbrado), marcadas como imagen de demostración |

## 4. Guion sugerido de la demostración (casos de uso)

| Paso | Quién | Dónde | Qué se muestra |
|---|---|---|---|
| 1 | Funcionario `bcastillo` | Web | Registrar una solicitud con fecha de compromiso; aparece en el **TUBO** |
| 2 | Funcionario | **App móvil** | Abre el compromiso, **toma y sube la foto de evidencia**, lo marca realizado |
| 3 | Coordinadora `emunoz` | App o web (**Validación**) | Ve la foto en la bandeja y **aprueba** (o rechaza con motivo y el funcionario corrige) |
| 4 | Delegada `arojas` | Web | Tablero y semáforo del equipo, TUBO con columna Vencido, informe exportable |
| 5 | Coordinadora | Web | Resultados por delegación y métricas (tablero e informes) |

## 5. Estado de la solución (para el informe y el punto 4 de la presentación)

**Completamente operativo (web y API, probado):** acceso con bloqueo y límite por IP, recuperación de contraseña por
código, roles y permisos por módulo, restricción por delegación, catálogos y mantenedores, atenciones con historial
por vecino, organizaciones con directiva, matriz SGR con las 10 reglas del requerimiento, TUBO de compromisos en
tarjetas con columna Vencido, TUBO de cartas, evidencias validadas por contenido, **aprobación por delegado y
coordinación con vista previa de la foto y ciclo de corrección**, tablero y semáforo, informes y exportación a Excel,
auditoría, **API para la app móvil con token**, **publicación en AWS con HTTPS** (https://3.211.71.204, certificado
de Let's Encrypt con renovación automática; verificación del 10-12-2026: 19 de 19 controles).

**Parcial:** app móvil (en desarrollo por el equipo; la API que necesita está terminada); correo real (el sistema
puede enviar por SMTP, en la demostración los correos quedan en la bandeja de pruebas).

**Pendiente o mejora futura:** app para iPhone; antivirus para los archivos subidos; dominio propio (hoy la
dirección es la IP elástica; CloudFront no está permitido en el Learner Lab); notificaciones al teléfono; respaldo
automático de la base de datos fuera de la instancia.

## 6. Antes de la presentación (consideraciones finales del docente)

- [ ] El enlace https://3.211.71.204 funciona (laboratorio de AWS encendido con anticipación; si estuvo apagado
      más de 6 días, esperar un minuto a que el certificado se renueve solo).
- [ ] Usuarios de demostración habilitados y contraseña a mano (no se escribe en el informe).
- [ ] Datos de prueba preparados (compromisos con foto esperando aprobación).
- [ ] Web y app móvil funcionando con la versión publicada.
- [ ] Ensayo cronometrado: 10 minutos.
- [ ] Verificación ejecutada: `python scripts/verificar_despliegue.py https://3.211.71.204` (su salida sirve de
      evidencia; la del 10-12-2026 está en `docs/pruebas/verificacion_aws_ev4.txt`).
