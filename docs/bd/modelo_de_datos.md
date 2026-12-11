# Modelo de datos · SGR La Serena (EV2)

Base de datos relacional en **MySQL 8.0** (producción, AWS EC2) y SQLite (desarrollo y pruebas). El esquema lo generan las migraciones de Django; el volcado equivalente está en [`sgr_ev2_esquema_mysql.sql`](sgr_ev2_esquema_mysql.sql) (37 tablas, `utf8mb4_0900_ai_ci`, InnoDB; actualizado en la EV3 con la directiva vecinal y el TUBO de cartas, y en la EV4 con las sesiones de la app móvil).

| Archivo | Contenido |
|---|---|
| `sgr_ev2_esquema_mysql.sql` | `mysqldump --no-data` de la base migrada |
| `explain_mysql8_antes_de_optimizar.txt` | Planes de ejecución con 60.000 actividades y los índices iniciales |
| `explain_mysql8.txt` | Los mismos planes con los índices definitivos |
| `../../scripts/medir_consultas.py` | Script que carga el volumen y ejecuta `EXPLAIN ANALYZE` |

---

## 1. Diagrama entidad-relación

Se omiten los campos de control repetidos (`activo`, `creado`, `actualizado`) y las tablas internas de Django (sesiones, migraciones, tipos de contenido).

```mermaid
erDiagram
    DELEGACION ||--o{ USUARIO_DELEGACION : autoriza
    USUARIO ||--o{ USUARIO_DELEGACION : "trabaja en"
    ROL ||--o{ USUARIO : asigna
    ROL }o--o{ PERMISO : concede
    CARGO ||--o{ USUARIO : desempena
    USUARIO ||--o{ CODIGO_RECUPERACION : solicita

    TIPO_ATENCION ||--o{ SUB_ATENCION : agrupa
    SOLICITANTE ||--o{ ATENCION : recibe
    TIPO_ATENCION ||--o{ ATENCION : clasifica
    SUB_ATENCION ||--o{ ATENCION : detalla
    DELEGACION ||--o{ ATENCION : registra
    USUARIO ||--o{ ATENCION : atiende
    ATENCION ||--o{ SEGUIMIENTO_ATENCION : "se sigue"
    USUARIO ||--o{ SEGUIMIENTO_ATENCION : registra

    PERIODO ||--o{ META_CARGO : define
    CARGO ||--o{ META_CARGO : "tiene metas"
    ITEM_MEDICION ||--o{ META_CARGO : mide

    PERIODO ||--o{ ACTIVIDAD : imputa
    DELEGACION ||--o{ ACTIVIDAD : "ocurre en"
    USUARIO ||--o{ ACTIVIDAD : registra
    ITEM_MEDICION ||--o{ ACTIVIDAD : "suma a"
    ORGANIZACION |o--o{ ACTIVIDAD : beneficia
    SECTOR |o--o{ ACTIVIDAD : "ocurre en"
    USUARIO |o--o{ ACTIVIDAD : valida
    ACTIVIDAD ||--o{ HISTORIAL_ACTIVIDAD : "cambia de estado"
    ACTIVIDAD ||--o{ EVIDENCIA : respalda

    PERIODO ||--o{ AUSENCIA : ajusta
    USUARIO ||--o{ AUSENCIA : "se ausenta"
    PERIODO ||--o{ OBSERVACION : "bonifica o descuenta"
    USUARIO ||--o{ OBSERVACION : recibe

    TIPO_ORGANIZACION ||--o{ ORGANIZACION : clasifica
    DELEGACION |o--o{ ORGANIZACION : "territorio de"
    DELEGACION ||--o{ SECTOR : "se divide en"
    SECTOR |o--o{ ORGANIZACION : "funciona en"
    ORGANIZACION ||--o{ ENCARGADO_ORGANIZACION : "tiene a cargo"
    USUARIO ||--o{ ENCARGADO_ORGANIZACION : "es encargado"
    ORGANIZACION ||--o{ DIRIGENTE_ORGANIZACION : "tiene directiva"
    SOLICITANTE ||--o{ DIRIGENTE_ORGANIZACION : "es dirigente"
    ATENCION |o--o| ACTIVIDAD : "se envía a compromiso"

    DELEGACION ||--o{ CARTA : recibe
    ORGANIZACION |o--o{ CARTA : remite
    USUARIO |o--o{ CARTA : "hace el seguimiento"
    CARTA ||--o{ HISTORIAL_CARTA : "cambia de estado"
    USUARIO |o--o{ AUDITORIA : genera
    USUARIO ||--o{ TOKEN_APP : "inicia sesión en la app"

    USUARIO {
        bigint id PK
        varchar nombre_usuario UK
        varchar correo UK
        bigint rol_id FK
        bigint cargo_id FK
        smallint intentos_fallidos
        datetime bloqueado_hasta
    }
    ATENCION {
        bigint id PK
        bigint solicitante_id FK
        bigint subatencion_id FK
        bigint delegacion_id FK
        varchar estado "ABIERTA o CERRADA"
        datetime cerrada "null si abierta"
        bigint cerrada_por_id FK
    }
    SEGUIMIENTO_ATENCION {
        bigint id PK
        bigint atencion_id FK
        varchar tipo "NOTA, CIERRE o REAPERTURA"
        text comentario
        bigint usuario_id FK
        datetime creado
    }
    PERIODO {
        bigint id PK
        varchar nombre UK
        date inicio
        date termino
        varchar estado "ABIERTO o CERRADO"
        smallint tope_item "regla 7 (120)"
        smallint tope_total "150"
        smallint bono_felicitacion
        smallint descuento_reclamo
        smallint umbral_naranjo
        smallint marca_abierto UK "columna generada"
    }
    META_CARGO {
        bigint id PK
        bigint periodo_id FK
        bigint cargo_id FK
        bigint item_id FK
        int meta
        decimal ponderador
    }
    ACTIVIDAD {
        bigint id PK
        bigint periodo_id FK
        bigint delegacion_id FK
        bigint funcionario_id FK
        bigint item_id FK
        bigint organizacion_id FK
        varchar naturaleza "ACCION o GESTION (regla 5)"
        date fecha "cuando ocurrio"
        date ingresada_el "regla 3"
        varchar solicitante_nombre "regla 2"
        varchar solicitante_telefono "regla 2"
        bool solicitante_es_delegado "regla 1"
        varchar estado "ingresado, pendiente, en proceso, vencido, realizado"
        date fecha_compromiso "TUBO"
        varchar validacion
        bool puntua
        char token_envio UK
    }
    EVIDENCIA {
        bigint id PK
        bigint actividad_id FK
        varchar archivo "nombre aleatorio"
        varchar nombre_original
        varchar tipo_mime
        int tamano
    }
    AUSENCIA {
        bigint id PK
        bigint periodo_id FK
        bigint funcionario_id FK
        varchar tipo
        date desde
        date hasta
        bigint registrada_por_id FK
    }
    OBSERVACION {
        bigint id PK
        bigint periodo_id FK
        varchar tipo "FELICITACION o RECLAMO"
        bigint funcionario_id FK
        varchar respaldo "obligatorio (regla 8)"
        bigint registrada_por_id FK
    }
    ORGANIZACION {
        bigint id PK
        varchar nombre
        bigint tipo_id FK
        bigint delegacion_id FK
        bigint sector_id FK "null: sin sector"
        int registro_pj UK
        bool verificada
        varchar observacion
    }
    SECTOR {
        bigint id PK
        varchar codigo UK "SEC001"
        varchar nombre "único por delegación"
        bigint delegacion_id FK
    }
    ENCARGADO_ORGANIZACION {
        bigint id PK
        bigint organizacion_id FK
        bigint usuario_id FK "funcionario municipal"
        smallint orden "puesto 1 a 3"
        datetime asignado_el
    }
    DIRIGENTE_ORGANIZACION {
        bigint id PK
        bigint organizacion_id FK
        varchar cargo "presidente, tesorero, encargado"
        bigint vecino_id FK "solicitante por RUT"
        datetime asignado_el
    }
    CARTA {
        bigint id PK
        bigint delegacion_id FK
        date fecha "recepción"
        int numero "N.º Oficina de Partes, null"
        varchar para "alcaldesa, delegado, otro"
        varchar remitente
        bigint organizacion_id FK "null"
        varchar contacto "teléfono o correo"
        varchar tema "actividad o tema"
        date fecha_actividad "null: sin fecha"
        bigint encargado_id FK "null"
        varchar estado "en proceso, vencida, aprobada, finalizada, no aplica"
        varchar pronunciamiento "gabinete, delegado, alcaldesa, no aplica"
        varchar derivada_a
        date fecha_cierre "null mientras está en proceso"
    }
    HISTORIAL_CARTA {
        bigint id PK
        bigint carta_id FK
        bigint usuario_id FK
        varchar estado_anterior
        varchar estado_nuevo
        varchar observacion
    }
    TOKEN_APP {
        bigint id PK
        bigint usuario_id FK
        char huella UK "SHA-256 del token; el token nunca se guarda"
        varchar dispositivo
        datetime creado
        datetime usado "último uso"
        datetime vence
        datetime revocado "null mientras está abierta"
    }
```

### Entidades por módulo

| Módulo | Tablas | Para qué |
|---|---|---|
| Catálogos | `catalogos_delegacion`, `catalogos_sector`, `catalogos_itemmedicion`, `catalogos_cargo`, `catalogos_tipoatencion`, `catalogos_subatencion` | Datos maestros que mantiene la coordinación; los sectores son las partes del territorio de cada delegación (revisión EV2) |
| Cuentas | `cuentas_usuario`, `cuentas_rol`, `cuentas_permiso`, `cuentas_rol_permisos`, `cuentas_usuario_delegaciones`, `cuentas_codigorecuperacion`, `cuentas_correosaliente` | Acceso, perfiles, alcance por delegación y recuperación de clave |
| Atenciones | `atenciones_solicitante`, `atenciones_atencion`, `atenciones_seguimientoatencion` | Atención a vecinos por RUT (EV1), con estado abierta/cerrada y su seguimiento (corrección EV2) |
| Matriz SGR | `gestion_periodo`, `gestion_metacargo`, `gestion_actividad`, `gestion_historialactividad`, `gestion_evidencia`, `gestion_ausencia`, `gestion_observacion` | Las hojas por cargo, SEMÁFORO, TUBO, FELICITACIONES y RECLAMOS del Excel trimestral |
| Organizaciones | `gestion_tipoorganizacion`, `gestion_organizacion`, `gestion_encargadoorganizacion`, `gestion_dirigenteorganizacion` | Base JJVV y organizaciones funcionales por territorio y sector, con hasta 3 funcionarios municipales encargados (revisión EV2) y su directiva vecinal por RUT |
| TUBO de cartas | `cartas_carta`, `cartas_historialcarta` | Hoja «TUBO CARTAS»: cartas de Oficina de Partes de cada delegación y su seguimiento (EV3) |
| Control | `core_auditoria` | Bitácora de operaciones y accesos denegados |
| App móvil | `api_tokenapp` | Sesiones de la app (EV4): huella SHA-256 del token, dispositivo, vencimiento y cierre |

### Del Excel a la base

| Hoja del Excel trimestral | Dónde queda |
|---|---|
| Una hoja por cargo (metas y ponderaciones) | `gestion_metacargo` (período × cargo × ítem) |
| Filas de actividades y TUBO | `gestion_actividad` (con `fecha_compromiso` para el TUBO; vencida = fecha de compromiso pasada sin realizar, como el relleno rojo de la hoja) |
| TUBO CARTAS (seguimiento de cartas de Oficina de Partes) | `cartas_carta` (una fila por carta) y `cartas_historialcarta`; el resumen por estado y sus porcentajes se calculan, no se guardan |
| Columna «TERRITORIO» del TUBO (lista de sectores) | `catalogos_sector`, referenciado por `gestion_actividad.sector_id` y `gestion_organizacion.sector_id` |
| SEMÁFORO (días de ausencia) | `gestion_ausencia`; los días efectivos se calculan |
| FELICITACIONES y RECLAMOS | `gestion_observacion` con respaldo obligatorio |
| RESUMEN | No se guarda: se calcula en `gestion/calculos.py` desde las tablas anteriores |
| Parámetros (topes, bono, descuento, umbrales) | Columnas de `gestion_periodo`, editables por período |

---

## 2. Normalización

### Primera forma normal (1FN)

- Cada columna guarda un solo valor. En el Excel una celda podía tener «3 CLUBES» o varios teléfonos; en la base, `socios` es entero y el texto dudoso queda en `observacion` al importar.
- No hay grupos repetidos: las metas de un cargo no son 29 columnas de una hoja, son 29 filas de `gestion_metacargo`. Del mismo modo, los encargados no son columnas «encargado 1, 2, 3» en la organización: son hasta 3 filas de `gestion_encargadoorganizacion` (organización × funcionario), y el nombre del funcionario está solo en `cuentas_usuario`.
- Cada tabla tiene clave primaria (`id`, entero de 64 bits).

### Segunda forma normal (2FN)

- Las tablas con clave compuesta natural (`gestion_metacargo`: período + cargo + ítem; `cuentas_permiso`: módulo + acción) tienen restricción `UNIQUE` sobre esa combinación, y sus columnas no clave (`meta`, `ponderador`) dependen de la combinación completa, no de una parte.
- El nombre del ítem o del cargo no se repite en las metas: se referencia por clave foránea.

### Tercera forma normal (3FN)

- Ningún dato no clave depende de otro dato no clave. El nombre de la delegación, del sector, del ítem, del cargo o del tipo de organización está una sola vez en su catálogo. El texto «Las Compañías · sector Toqui» que se ve en pantalla no se guarda: se arma desde la delegación y el sector.
- El resultado de la matriz (cumplimiento, total, semáforo, resultado de equipo) **no se guarda**: se calcula con consultas agregadas. Así no puede quedar desactualizado cuando se valida, rechaza o cierra una actividad.

### Desnormalizaciones deliberadas (y por qué)

| Columna | Dependencia | Justificación | Cómo se mantiene consistente |
|---|---|---|---|
| `actividad.periodo_id` | Se podría deducir de `fecha` | Un período cerrado congela sus actividades; además evita un rango de fechas en cada consulta del tablero | La vista asigna el período abierto y rechaza fechas fuera de él |
| `actividad.delegacion_id` | Un usuario puede tener varias delegaciones | Es la delegación **en la que se hizo** la actividad (la activa al registrar), no un dato del usuario | Lo asigna el servidor; no viene del formulario (prueba RG-16) |
| `actividad.puntua`, `motivo_sin_puntaje` | Se derivan de las reglas 1, 2 y 5 | Permite sumar con `COUNT` sobre un índice en vez de evaluar reglas fila por fila | Se recalculan en cada guardado (`aplicar_reglas_de_puntaje`) |
| `actividad.solicitante_nombre`, `solicitante_telefono` | Parecido a `atenciones_solicitante` | Es el contacto **en el momento de la solicitud** (regla 2) y muchas actividades no tienen RUT; no es el maestro de vecinos | Teléfono normalizado a +56 |
| `auditoria.usuario_texto`, `delegacion` | Nombre del usuario | La bitácora debe seguir legible aunque el usuario cambie de nombre o se desactive | Solo se escribe una vez |
| `periodo.marca_abierto` | Se deriva de `estado` | MySQL no admite índices únicos parciales; la columna generada (1 si está abierto, NULL si no) con índice único impide un segundo período abierto en la propia base | La calcula MySQL (`GENERATED ALWAYS … STORED`) |

---

## 3. Integridad

| Regla | Dónde se garantiza |
|---|---|
| Claves foráneas | `FOREIGN KEY` en InnoDB; borrado `PROTECT` en catálogos: no se elimina un ítem, cargo o delegación en uso (pruebas PI-xx) |
| Unicidad sin distinguir mayúsculas | Índices sobre `LOWER(nombre)` en catálogos (`delegacion_nombre_unico_ci`, `item_nombre_unico_ci`, …); el sector es único **dentro de su delegación** (`sector_nombre_por_delegacion_ci`) |
| Máximo 3 encargados por organización, sin repetir | `CHECK (orden BETWEEN 1 AND 3)` (`encargado_maximo_tres`), `UNIQUE (organizacion_id, orden)` y `UNIQUE (organizacion_id, usuario_id)` (prueba PG-11). Que el encargado trabaje en la delegación de la organización, y que el sector sea de esa delegación, lo valida el formulario (pruebas PG-02, PG-04 y PG-09) |
| Un solo período abierto | Índice único sobre `marca_abierto` (prueba PV-16) |
| Fechas coherentes | `CHECK (termino > inicio)` en períodos y `CHECK (hasta >= desde)` en ausencias |
| Una meta por cargo e ítem en cada período | `UNIQUE (periodo_id, cargo_id, item_id)` |
| Sin doble envío | `UNIQUE (token_envio)` en actividades y atenciones (RG-15, UI-07) |
| Una organización por registro de personalidad jurídica | `UNIQUE (registro_pj)` |
| Carta de la delegación activa y su seguimiento | `cartas_carta.delegacion_id` lo asigna el servidor; el encargado y la organización deben ser de esa delegación (formulario, prueba PY-02); `fecha_cierre` se fija al cerrar y se borra al reabrir; cada cambio de estado deja una fila en `cartas_historialcarta` (PY-05, PY-07) |
| Cupo diario (regla 3) bajo concurrencia | `SELECT … FOR UPDATE` sobre el usuario dentro de la transacción del registro |
| Sesiones de la app | `UNIQUE (huella)` en `api_tokenapp`; índice `token_usuario_abierto (usuario_id, revocado)` para contar las sesiones abiertas (máximo 5 por cuenta) y cerrarlas todas al cambiar la contraseña (AM-04, AM-06) |
| Aprobación y corrección de evidencias | Al aprobar o rechazar quedan `validacion`, `validada_por_id` y `validada_en` en la actividad, más la fila de auditoría; una nueva evidencia sobre una actividad rechazada la devuelve a «Por validar» conservando `motivo_rechazo` (AM-14, AC-03) |

---

## 4. Índices y optimización

Se midió con **60.000 actividades** (≈ un año de 6 delegaciones) en MySQL 8.0 con `EXPLAIN ANALYZE` (`scripts/medir_consultas.py`).

| Consulta | Índice | Antes | Después | Cambio |
|---|---|---|---|---|
| Ingresos del día (regla 3) | `act_ingresos_diarios (funcionario, ingresada_el)` | 0,7 ms | 0,6 ms | Búsqueda directa de 64 filas |
| Avance por ítem del período | `act_avance_item (funcionario, periodo, estado, puntua, validacion, item)` | 13,7 ms | **2,1 ms** | Pasó de leer 4.004 filas completas a un **índice cubriente** (no toca la tabla) |
| Listado de la delegación | `act_delegacion_fecha (delegacion, fecha DESC, id DESC)` | 0,7 ms | 0,5 ms | Lee solo las 25 filas de la página |
| Bandeja de validación | `act_bandeja_validacion (delegacion, validacion, fecha DESC, id DESC)` | 13,0 ms | **0,5 ms** | Antes ordenaba 12.236 filas en memoria; ahora lee 25 en orden desde el índice |
| Matriz completa de una delegación | (todas las anteriores) | 158 ms | 109–136 ms | 6 consultas agregadas, sin N+1 (prueba PF-01) |

Otras decisiones:

- **Sin N+1**: el tablero hace las mismas consultas con 10 o con 500 actividades (PF-01). El cálculo usa `values().annotate(Count)` por funcionario e ítem en vez de recorrer filas.
- **Paginación** de 25 filas en todos los listados.
- **Búsqueda de organizaciones** por nombre sin distinguir mayúsculas con índice funcional `org_nombre_ci (LOWER(nombre))`.
- **Archivos fuera de la base**: las evidencias se guardan en disco con nombre aleatorio; la base guarda solo la ruta, el tipo y el tamaño.

Para repetir la medición:

```bash
SGR_DB_MOTOR=mysql python manage.py migrate
SGR_DB_MOTOR=mysql python manage.py sgr_inicializar --demo
SGR_DB_MOTOR=mysql python scripts/medir_consultas.py --volumen 60000 > docs/bd/explain_mysql8.txt
```

Use una base de pruebas: el script agrega actividades sintéticas.
