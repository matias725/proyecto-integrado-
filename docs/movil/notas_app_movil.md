# App móvil del SGR · notas para quien la programa (EV4)

Estas notas son todo lo que necesitas para hacer la app: qué debe mostrar en la presentación, cómo se conecta al
servidor, cada llamada con ejemplos y los errores que puede recibir. **El servidor (API) ya está hecho, publicado en
AWS y probado con pruebas automáticas**; la app solo tiene que consumirlo.

> **La app ya está hecha** en [`movil/`](../../movil/README.md) siguiendo estas notas (Android, iPhone y tablet), con
> sus pruebas en [`pruebas_app_movil.md`](pruebas_app_movil.md).

> Lo que pide el profesor (EV4): *«El uso de la aplicación móvil, demostrando la carga de evidencias asociadas a un
> compromiso y el proceso de aprobación por parte del coordinador, ya sea desde la aplicación móvil o desde la
> plataforma web.»* Android primero; iPhone después, con el mismo código.

---

## 1. Qué tiene que hacer la app (alcance mínimo para la demo)

| # | Pantalla | Quién la usa | Qué hace | Llamadas |
|---|---|---|---|---|
| 1 | **Inicio de sesión** | Todos | Usuario (o correo) y contraseña. Guarda el token. | `POST /sesion/` |
| 2 | **Inicio** | Todos | Nombre, rol, delegación y números del período: compromisos por estado, vencidos, sin evidencia; para quien aprueba, «Por validar»; «Mi cumplimiento» como en el tablero de la web. | `GET /resumen/` |
| 3 | **Mis compromisos** | Funcionario | Lista con folio, título, estado, fecha de compromiso, marca de vencido y cantidad de fotos. Filtros: estado y «vencidos». Búsqueda. | `GET /compromisos/` |
| 4 | **Detalle del compromiso** | Funcionario | Datos, fotos ya subidas, historial. Botones **Tomar foto** / **Elegir de la galería** y **Marcar realizado**. | `GET /compromisos/{id}/`, `POST /compromisos/{id}/evidencias/`, `POST /compromisos/{id}/estado/` |
| 5 | **Validación** | Coordinación y delegado | Compromisos con foto que esperan revisión. Al abrir uno: la foto grande, **Aprobar** o **Rechazar** (con motivo). | `GET /aprobaciones/`, `GET /compromisos/{id}/`, `POST /compromisos/{id}/aprobacion/` |
| 6 | **Cerrar sesión** | Todos | Borra el token del teléfono y lo invalida en el servidor. | `DELETE /sesion/` |

Muestra u oculta cada botón según lo que diga el servidor (`usuario.puede` al iniciar sesión y `permisos` en el
detalle). El servidor vuelve a validar todo: aunque la app mostrara un botón por error, la acción no pasaría.

---

## 2. Tecnología recomendada: React Native con Expo

- **Un solo código para Android y iPhone.** Se parte por Android y después se compila para iPhone sin reescribir.
- **Se prueba en el teléfono al instante** con la app **Expo Go** (escaneando un QR), sin instalar Android Studio.
- **JavaScript**, el mismo lenguaje que ya usa la web del proyecto.
- Librerías listas para lo que se necesita: cámara y galería (`expo-image-picker`), reducir el tamaño de la foto
  (`expo-image-manipulator`) y guardar el token de forma segura (`expo-secure-store`).

Para empezar (Node.js LTS instalado):

```bash
npx create-expo-app@latest sgr-movil
cd sgr-movil
npx expo install expo-secure-store expo-image-picker expo-image-manipulator
npx expo start            # escanear el QR con Expo Go en el teléfono Android
```

Para la presentación conviene instalar la app como **APK** (no depende de la red de la sala para cargar el código):

```bash
npm install -g eas-cli
eas login                 # cuenta gratuita de Expo
eas build:configure
# en eas.json, dentro de "build": "preview": { "android": { "buildType": "apk" } }
eas build -p android --profile preview      # al terminar entrega un enlace para descargar el .apk
```

iPhone (más adelante): con el mismo proyecto se prueba en Expo Go de iOS; para instalarla como app propia se
necesita una cuenta de Apple Developer.

---

## 3. Conexión con el servidor

| Dato | Valor |
|---|---|
| **Dirección base de la API** | `https://3.211.71.204/api/v1/` |
| Por HTTP | `http://3.211.71.204/…` responde 301 hacia HTTPS. La app usa siempre `https://` (al seguir una redirección, un POST puede llegar como GET) |
| Formato | JSON en UTF-8 (las fotos van como `multipart/form-data`) |
| Autenticación | Cabecera `Authorization: Bearer <token>` en todas las llamadas salvo `GET /` y `POST /sesion/` |
| Vigencia del token | 7 días. Se invalida al cerrar sesión, al cambiar la contraseña o si se desactiva la cuenta |
| Prueba de conexión | `GET /api/v1/` responde sin sesión: `{"api": "...", "version": 1, "sistema": "ev4-4.1.0"}` |

- Las direcciones funcionan **con o sin barra final** (`/compromisos/` o `/compromisos`).
- El servidor usa **HTTPS** con un certificado válido de Let's Encrypt emitido para la IP: Android no necesita
  configuración especial (no activar `usesCleartextTraffic`).
- **No fijar el certificado en la app** (*certificate pinning*): se renueva solo cada pocos días y cambia.
- El servidor del Learner Lab se apaga cuando termina la sesión del laboratorio. Si la app no conecta (la conexión
  queda esperando hasta agotar el tiempo), pide que enciendan el laboratorio.

### Cuentas de prueba

Son las mismas de la web (datos ficticios). **La contraseña no está en el repositorio: pídela al equipo.**

| Usuario | Perfil | Para probar |
|---|---|---|
| `bcastillo` | Funcionario · Delegación Rural (DEL06) | Mis compromisos, subir foto, marcar realizado |
| `cvega` | Funcionaria · Delegación Rural | Otro funcionario (no ve los compromisos de Bruno) |
| `emunoz` | **Coordinadora** (todas las delegaciones) | Bandeja «Validación», aprobar y rechazar |
| `arojas` | Delegada · Rural y La Antena | También aprueba (menos sus propios compromisos) |
| `lectura` | Consultor | No tiene compromisos ni aprueba (sirve para probar el 403) |

Desde el primer momento hay 4 compromisos de la Delegación Rural **con foto, esperando aprobación** (fotos
sintéticas de demostración): la bandeja de `emunoz` no aparece vacía.

---

## 4. Llamadas de la API

En los ejemplos, `BASE` = dirección base de la API. Todas las respuestas de error tienen la misma forma:

```json
{"error": "Mensaje para mostrar a la persona", "codigo": "clave_para_la_app"}
```

Muestra `error` tal cual (ya viene en español y pensado para el usuario) y usa `codigo` para decidir qué hacer.

### 4.1 Iniciar sesión · `POST /sesion/`

```http
POST BASE/sesion/
Content-Type: application/json

{"usuario": "bcastillo", "clave": "••••••••", "dispositivo": "Android · Samsung A15"}
```

`usuario` acepta el nombre de usuario o el correo. `dispositivo` es opcional (queda en la auditoría).

Respuesta `200`:

```json
{
  "token": "sgr_3Jq…",
  "tipo": "Bearer",
  "vence": "2026-12-16T21:05:12.345678+00:00",
  "usuario": {
    "id": 4, "nombre": "Bruno Castillo Peña", "usuario": "bcastillo",
    "rol": {"codigo": "ROL04", "nombre": "Funcionario"},
    "cargo": "Gestor social",
    "delegaciones": [{"codigo": "DEL06", "nombre": "Delegación Rural"}],
    "puede": {"ver_compromisos": true, "subir_evidencias": true, "mover_compromisos": true, "aprobar": false}
  }
}
```

| HTTP | `codigo` | Qué mostrar |
|---|---|---|
| 401 | `credenciales` | «Usuario, correo o contraseña incorrectos…» (mismo mensaje exista o no la cuenta) |
| 423 | `bloqueada` | Cuenta bloqueada 10 minutos tras 5 intentos fallidos |
| 403 | `inactiva` | Cuenta desactivada |
| 400 | `campos` | Faltan usuario o contraseña |
| 429 | `limite` | Demasiados intentos desde esa conexión: esperar 15 minutos |

**Guarda el token con `expo-secure-store`, nunca la contraseña.**

### 4.2 Cerrar sesión · `DELETE /sesion/`

Con la cabecera `Authorization`. Responde `204` sin contenido. Después, borra el token del teléfono.

### 4.3 Perfil · `GET /yo/`

Devuelve `{"usuario": {…igual que al iniciar sesión…}, "periodo": {…}, "sesion_vence": "…"}`. Útil al abrir la app
para comprobar que el token guardado sigue sirviendo (si responde `401`, volver a la pantalla de inicio de sesión).

### 4.4 Resumen para la pantalla de inicio · `GET /resumen/`

```json
{
  "periodo": {"id": 3, "nombre": "Trimestre 2026-Q4", "inicio": "2026-10-01", "termino": "2026-12-31", "abierto": true},
  "compromisos": {
    "total": 29,
    "por_estado": {"INGRESADO": 3, "PENDIENTE": 4, "EN_PROCESO": 5, "VENCIDO": 6, "REALIZADO": 11},
    "vencidas": 9, "sin_evidencia": 17, "rechazadas": 1
  },
  "por_aprobar": null,
  "cumplimiento": {
    "porcentaje": 72.5, "color": "ambar", "sin_metas": false, "bajo_minimo": true,
    "minimo": 80, "tope": 120, "esperado_al_dia": 78.3, "dia": 72, "dias": 92,
    "equipo": null
  }
}
```

- `por_aprobar` trae un número solo para quien aprueba (coordinación o delegado); para el funcionario es `null`.
- `cumplimiento` (desde `ev4-4.1.0`) es **lo mismo que muestra el tablero de la web**:
  - `porcentaje` es «Mi cumplimiento» (% de la meta del trimestre, con los ponderadores de su cargo), y `color` su
    semáforo: `verde`, `ambar`, `rojo` o `neutro`.
  - `minimo` es el cumplimiento mínimo exigido y `tope` el máximo; `esperado_al_dia` es lo que debería llevar hoy
    (día `dia` de `dias`). `bajo_minimo` es `true` si está bajo el mínimo.
  - Quien no tiene metas propias (delegado, coordinación) recibe `sin_metas: true`, `porcentaje: null` y
    `color: "neutro"`.
  - Para quien ve al equipo, `equipo` trae el «Resultado del equipo», que es `null` para el funcionario. Ejemplo:
    `{"promedio": 65.1, "color": "ambar", "integrantes": 5, "bajo_minimo": 2, "delegacion": null}`. Es de todas
    sus delegaciones, o de una con `GET /resumen/?delegacion=DEL06`; en ese caso `delegacion` trae
    `{"codigo", "nombre"}`.

### 4.5 Lista de compromisos · `GET /compromisos/`

Parámetros opcionales (en la URL):

| Parámetro | Valores | Para qué |
|---|---|---|
| `estado` | `INGRESADO`, `PENDIENTE`, `EN_PROCESO`, `VENCIDO`, `REALIZADO` | Filtrar por columna del TUBO |
| `plazo` | `vencidas`, `semana` | Vencidos, o que vencen en los próximos 7 días |
| `validacion` | `PENDIENTE`, `VALIDADA`, `RECHAZADA` | Estado de aprobación |
| `q` | texto | Busca en título, detalle, lugar, organización o folio (`AC-2026-000123` o `123`) |
| `mios` | `1` | Solo los propios (útil para el delegado, que ve los de todo su equipo) |
| `delegacion` | `DEL06`… | Solo una delegación (coordinación y delegados con varias) |
| `evidencia` | `sin`, `con` | `sin`: abiertos (no realizados) sin ninguna foto, el mismo conjunto que cuenta `sin_evidencia` del resumen · `con`: con al menos una foto (desde `ev4-4.1.0`) |
| `pagina`, `por_pagina` | `1…` y `10`, `20` o `50` | Paginación (por defecto 20) |

El funcionario ve **solo sus compromisos**; el delegado, los de sus delegaciones; la coordinación, todos. Vienen
primero los abiertos más urgentes y al final los realizados. Respuesta:

```json
{
  "total": 29, "pagina": 1, "paginas": 2, "por_pagina": 20,
  "periodo": {"id": 3, "nombre": "Trimestre 2026-Q4", "…": "…"},
  "resultados": [
    {
      "id": 1234, "folio": "AC-2026-001234", "titulo": "Retiro de escombros en pasaje Los Olivos",
      "estado": "EN_PROCESO", "estado_nombre": "En proceso",
      "fecha": "2026-11-28", "fecha_compromiso": "2026-12-05",
      "vencida": true, "plazo": {"texto": "Vencida · 4 días de atraso", "clase": "vencido"},
      "validacion": "PENDIENTE", "validacion_nombre": "Por validar", "puntua": true,
      "motivo_rechazo": null, "corregida": false,
      "responsable": {"id": 4, "nombre": "Bruno Castillo Peña"},
      "delegacion": {"codigo": "DEL06", "nombre": "Delegación Rural"},
      "item": {"codigo": "IT020", "nombre": "Atención de requerimiento de usuario"},
      "lugar": "Las Rojas · pasaje Los Olivos",
      "organizacion": "Junta de Vecinos Las Rojas",
      "total_evidencias": 0,
      "url_web": "https://3.211.71.204/actividades/1234/"
    }
  ]
}
```

- `puntua` (desde `ev4-4.1.0`) dice si el compromiso **suma puntaje**, como la columna «Puntaje: Suma / No suma» de la
  bandeja de validación de la web. Un rechazo hace que deje de sumar.
- `plazo` es `null` cuando no está vencido ni vence en 7 días. `clase` puede ser `vencido` (rojo), `hoy` o
  `proximo` (ámbar), igual que las tarjetas del TUBO en la web.
- La API **no entrega nombres ni teléfonos de vecinos**: la app no los necesita (protección de datos personales).

### 4.6 Detalle · `GET /compromisos/{id}/`

Lo mismo de la lista más:

```json
{
  "descripcion": "La vecina pide retirar escombros que bloquean el pasaje.",
  "area_apoyo": "DISERCO", "origen": "Externa (en terreno)", "fecha_cierre": null,
  "periodo": {"id": 3, "…": "…"},
  "validada_por": null, "validada_en": null,
  "evidencias": [
    {"id": 77, "nombre": "evidencia.jpg", "descripcion": "Pasaje despejado", "tipo": "image/jpeg",
     "es_imagen": true, "tamano": 812345, "subida_por": "Bruno Castillo Peña",
     "subida_en": "2026-12-14T11:52:03+00:00", "url": "https://3.211.71.204/api/v1/evidencias/77/archivo"}
  ],
  "historial": [
    {"fecha": "…", "usuario": "Bruno Castillo Peña", "estado_anterior": "PENDIENTE", "estado_nuevo": "EN_PROCESO",
     "observacion": "Se coordinó con la cuadrilla"}
  ],
  "permisos": {"subir_evidencia": true, "aprobar": false, "mover": true,
               "estados_posibles": ["INGRESADO", "PENDIENTE", "REALIZADO"]}
}
```

- `permisos` dice qué botones mostrar a la persona conectada. `estados_posibles` ya excluye el estado actual y
  «VENCIDO» si la fecha de compromiso todavía no pasa.
- Un compromiso de otro funcionario o de otra delegación responde `404` (`no_encontrado`).

### 4.7 Subir una foto de evidencia · `POST /compromisos/{id}/evidencias/`

`multipart/form-data` con los campos `archivo` (obligatorio) y `descripcion` (opcional, hasta 200 caracteres).

- **Formatos: JPG, PNG o PDF. Máximo 2 MB.** El servidor revisa el contenido del archivo, no solo la extensión.
- **Las fotos de un teléfono suelen pesar más de 2 MB**: redúcelas antes de subirlas (ver el ejemplo de la
  sección 5: 1600 px de ancho y calidad 0,7 quedan cerca de 300–600 KB).
- Solo el **responsable** del compromiso sube evidencias, y solo con el período abierto.

Respuesta `201`:

```json
{
  "evidencia": {"id": 78, "nombre": "evidencia.jpg", "es_imagen": true, "url": "https://3.211.71.204/api/v1/evidencias/78/archivo", "…": "…"},
  "volvio_a_revision": false,
  "compromiso": {"id": 1234, "total_evidencias": 1, "validacion": "PENDIENTE", "…": "…"},
  "mensaje": "Evidencia adjuntada."
}
```

Si el compromiso estaba **rechazado**, la nueva foto es la corrección: vuelve a «Por validar»,
`volvio_a_revision` es `true` y el mensaje lo dice.

| HTTP | `codigo` | Caso |
|---|---|---|
| 400 | `archivo_invalido` | Formato no permitido, contenido que no corresponde, o más de 2 MB (`error` dice cuál) |
| 403 | `no_responsable` | Quien sube no es el responsable del compromiso |
| 409 | `periodo_cerrado` | El trimestre ya se cerró |

### 4.8 Ver la foto · `GET /evidencias/{id}/archivo`

Usa la `url` que viene en cada evidencia, **con la cabecera `Authorization`** (sin token responde `401`). Las
imágenes se entregan para mostrarse (no como descarga).

### 4.9 Mover en el TUBO · `POST /compromisos/{id}/estado/`

```json
{"estado": "REALIZADO", "observacion": "Escombros retirados con la cuadrilla"}
```

Igual que arrastrar la tarjeta en la web. `observacion` es opcional. Al pasar a `REALIZADO` queda la fecha de
cierre. Errores: `400 estado` (estado no válido, o «VENCIDO» con la fecha aún vigente), `409 mismo_estado`,
`403 no_responsable`, `409 periodo_cerrado`. La coordinación no mueve tarjetas (`403 sin_permiso`).

### 4.10 Bandeja por aprobar · `GET /aprobaciones/`

Solo coordinación y delegados. Compromisos del período abierto que esperan aprobación, **los más antiguos primero**,
sin los propios. Por defecto **solo los que ya tienen foto**; con `todas=1` aparecen también los que aún no la
tienen. Filtro opcional `delegacion=DEL06`. Misma forma que la lista de compromisos; `corregida: true` indica que
fue rechazado antes y el funcionario subió una nueva foto (el `motivo_rechazo` dice qué se pidió).

### 4.11 Aprobar o rechazar · `POST /compromisos/{id}/aprobacion/`

```json
{"decision": "aprobar"}
{"decision": "rechazar", "motivo": "La foto no muestra el pasaje despejado"}
```

El motivo es **obligatorio al rechazar** (mínimo 5 caracteres). Responde el detalle actualizado con
`"validacion": "VALIDADA"` o `"RECHAZADA"`, quién y cuándo (`validada_por`, `validada_en`) y un `mensaje`.

| HTTP | `codigo` | Caso |
|---|---|---|
| 400 | `decision` / `motivo` | Decisión distinta de aprobar/rechazar, o rechazo sin motivo |
| 403 | `propio` | Nadie aprueba sus propios compromisos |
| 403 | `sin_permiso` | El perfil no aprueba (funcionario, consultor) |
| 409 | `ya_decidido` | Ya fue aprobado o rechazado (por ejemplo, doble toque o la web se adelantó) |
| 409 | `periodo_cerrado` | El trimestre ya se cerró |

### 4.12 Errores comunes a todas las llamadas

| HTTP | `codigo` | Qué hacer en la app |
|---|---|---|
| 401 | `token_invalido` | Borrar el token guardado y volver a la pantalla de inicio de sesión |
| 403 | `sin_permiso` | Mostrar el mensaje; no reintentar |
| 404 | `no_encontrado` | Volver a la lista y recargarla |
| 400 | `json_invalido` | Error de programación: el cuerpo no es JSON |
| 405 | `metodo` | Error de programación: método equivocado |
| 502 | — | El servidor se está reiniciando (por ejemplo, durante una actualización): reintentar en unos segundos |
| (sin respuesta) | `sin_conexion` | Lo genera la propia app (código de la sección 5) cuando no hay red o el laboratorio está apagado |

---

## 5. Código de ejemplo (React Native / Expo)

### Cliente de la API

```js
// api.js
import * as SecureStore from 'expo-secure-store';

export const BASE = 'https://3.211.71.204/api/v1';

export async function token() {
  return SecureStore.getItemAsync('sgr_token');
}

export async function llamar(ruta, { metodo = 'GET', json, formulario, segundos = 20 } = {}) {
  const cabeceras = {};
  const t = await token();
  if (t) cabeceras.Authorization = `Bearer ${t}`;
  let cuerpo;
  if (json) { cabeceras['Content-Type'] = 'application/json'; cuerpo = JSON.stringify(json); }
  if (formulario) cuerpo = formulario;          // FormData: NO poner Content-Type a mano
  // Si el laboratorio está apagado la conexión queda esperando: se corta a los `segundos` con un mensaje claro
  const control = new AbortController();
  const reloj = setTimeout(() => control.abort(), segundos * 1000);
  let r;
  try {
    r = await fetch(`${BASE}${ruta}`, { method: metodo, headers: cabeceras, body: cuerpo, signal: control.signal });
  } catch {
    const e = new Error('No se pudo conectar con el servidor. Revisa tu conexión o si el laboratorio está encendido.');
    e.codigo = 'sin_conexion';
    throw e;
  } finally {
    clearTimeout(reloj);
  }
  if (r.status === 204) return null;
  const datos = await r.json().catch(() => ({ error: 'Respuesta inesperada del servidor.' }));
  if (!r.ok) {
    if (r.status === 401) await SecureStore.deleteItemAsync('sgr_token');
    const e = new Error(datos.error || `Error ${r.status}`);
    e.codigo = datos.codigo; e.http = r.status;
    throw e;
  }
  return datos;
}

export async function iniciarSesion(usuario, clave) {
  const datos = await llamar('/sesion/', { metodo: 'POST', json: { usuario, clave, dispositivo: 'App SGR Android' } });
  await SecureStore.setItemAsync('sgr_token', datos.token);
  return datos.usuario;
}

export async function cerrarSesion() {
  try { await llamar('/sesion/', { metodo: 'DELETE' }); } finally { await SecureStore.deleteItemAsync('sgr_token'); }
}
```

### Tomar la foto, reducirla y subirla

```js
import * as ImagePicker from 'expo-image-picker';
import * as ImageManipulator from 'expo-image-manipulator';
import { llamar } from './api';

export async function subirEvidencia(idCompromiso, descripcion, desdeCamara = true) {
  const permiso = desdeCamara
    ? await ImagePicker.requestCameraPermissionsAsync()
    : await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!permiso.granted) throw new Error('Se necesita permiso para usar la cámara o la galería.');

  const elegir = desdeCamara ? ImagePicker.launchCameraAsync : ImagePicker.launchImageLibraryAsync;
  const resultado = await elegir({ mediaTypes: ['images'], quality: 0.8 });
  if (resultado.canceled) return null;

  // El servidor acepta hasta 2 MB: se reduce a 1600 px de ancho y se guarda como JPG.
  // (Si tu versión de expo-image-manipulator ya no trae manipulateAsync, usa su API nueva
  //  ImageManipulator.manipulate(uri).resize(...).renderAsync() y saveAsync({ compress, format }).)
  const foto = await ImageManipulator.manipulateAsync(
    resultado.assets[0].uri,
    [{ resize: { width: 1600 } }],
    { compress: 0.7, format: ImageManipulator.SaveFormat.JPEG },
  );

  const formulario = new FormData();
  formulario.append('archivo', { uri: foto.uri, name: 'evidencia.jpg', type: 'image/jpeg' });
  formulario.append('descripcion', descripcion || '');
  return llamar(`/compromisos/${idCompromiso}/evidencias/`, { metodo: 'POST', formulario, segundos: 60 });
}
```

### Mostrar una foto protegida

```jsx
import { Image } from 'react-native';
// evidencia.url viene en el detalle; la imagen necesita el token en la cabecera
<Image source={{ uri: evidencia.url, headers: { Authorization: `Bearer ${tokenActual}` } }}
       style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: 8 }} resizeMode="cover" />
```

### Aprobar o rechazar

```js
await llamar(`/compromisos/${id}/aprobacion/`, { metodo: 'POST', json: { decision: 'aprobar' } });
await llamar(`/compromisos/${id}/aprobacion/`, { metodo: 'POST', json: { decision: 'rechazar', motivo } });
```

---

## 6. Guion de la demostración (EV4)

Tiempo total de exposición: 10 minutos para todo el equipo, así que la parte de la app debe durar **2 a 3 minutos**.

1. **Funcionario en el teléfono** (`bcastillo`): inicia sesión → la pantalla de inicio muestra sus números →
   «Mis compromisos» → abre un compromiso «En proceso» → **toma la foto** → la sube (mensaje «Evidencia adjuntada»)
   → **Marcar realizado**.
2. **Coordinadora** (`emunoz`), en la app o en la web (menú **Validación**, delegación Rural): el compromiso aparece
   primero, con la foto en miniatura → la abre → **Aprobar**. (Variante: **Rechazar** con motivo → Bruno sube otra
   foto → vuelve a la bandeja marcado «corregido» → Aprobar.)
3. **En la web**: el compromiso queda «Validada» con quién y cuándo; el tablero y el TUBO reflejan el cambio.

Antes de la presentación: laboratorio encendido, sesión iniciada en la app y en la web, foto de prueba tomada de
algo con sentido (un afiche, un escaño, un pasaje) y **datos ficticios** (nunca personas reales).

---

## 7. Checklist de pruebas de la app

- [ ] Inicio de sesión correcto, clave errónea (mensaje del servidor) y cuenta bloqueada.
- [ ] Al reabrir la app con el token guardado entra directo; con token vencido vuelve al inicio de sesión.
- [ ] Lista de compromisos con filtros (estado, vencidos) y búsqueda; los vencidos se ven en rojo.
- [ ] Subir foto con la cámara y desde la galería; una foto grande se reduce y sube sin error.
- [ ] Mensajes del servidor visibles para: formato no permitido, período cerrado, sin permiso.
- [ ] Marcar realizado; intentar «Vencido» con un compromiso a tiempo (el servidor lo rechaza).
- [ ] Coordinación: bandeja por aprobar con fotos, aprobar, rechazar sin motivo (error) y con motivo.
- [ ] Doble toque en «Aprobar»: el segundo responde «ya fue aprobado» y la app no se cae.
- [ ] Cerrar sesión: el token deja de servir (`401`).
- [ ] Sin conexión o con el servidor apagado: la app muestra un aviso, no se cierra.

## 8. Seguridad en la app

- Guardar el token solo en `expo-secure-store`; **nunca guardar la contraseña** ni escribir el token en `console.log`.
- No dejar usuarios ni contraseñas escritos en el código de la app ni en el repositorio.
- Usar siempre la dirección **HTTPS**.
- Las reglas (quién puede subir o aprobar, tamaño de archivos, período cerrado) las aplica el servidor: la app
  solo las refleja para que la persona entienda qué pasó.

## 9. Dónde mirar el código del servidor

| Qué | Archivo |
|---|---|
| Llamadas de la API | `api/views.py`, `api/urls.py` |
| Token, vigencia y cierre de sesiones | `api/models.py`, `api/autenticacion.py` |
| Forma de los JSON | `api/serializacion.py` |
| Reglas compartidas con la web | `gestion/servicios.py` |
| Pruebas automáticas de la API (sirven como ejemplos de uso) | `pruebas/test_api_movil.py` |

Revisiones del equipo de sistema a la app: [primera](revision_app_movil.md) (R-01 a R-15, S-1 a S-3),
[segunda](revision_app_movil_2.md) (PR #8 aprobado, datos nuevos de la API `ev4-4.1.0`) y
[tercera](revision_app_movil_3.md) (PR #10 aprobado con un ajuste, orden para unir los PR y ensayo de la demo).
