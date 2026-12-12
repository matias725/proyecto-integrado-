# Revisión de la app móvil · cambios sugeridos para Matías (EV4)

| | |
|---|---|
| Para | Matías Zepeda (app móvil) |
| Revisó | Equipo de sistema y AWS |
| Fecha | 11-12-2026 |
| Qué se revisó | Rama `claude/project-thread-rf0stw`, carpeta `movil/` (commits `5d3c82d` y `eaf47f4`) |
| Comparada con | La web publicada (https://3.211.71.204) y la API `/api/v1/` |
| Presentación | Lunes 14-12-2026, 8:51 (grupo 4) |

La app está muy bien hecha: cumple lo que pide la EV4 (el funcionario sube la foto de un compromiso y la coordinación
la aprueba o rechaza), usa bien la API, guarda el token de forma segura y funciona en teléfono y tablet. Lo que sigue
son ajustes para que se vea y se comporte **como la web**, para que la demo del lunes sea segura y para que los
resultados de pruebas que dice la documentación se puedan repetir.

---

## Cómo trabajar los cambios (para que se vea el trabajo en equipo)

1. Crea una rama a partir de la tuya, por ejemplo `ev4/app-movil-revision` (siguiendo `CONTRIBUTING.md`).
2. Haz **un commit por observación**, en español y con su código. Por ejemplo:
   `R-03 Colores institucionales iguales a la web`.
3. Al terminar, abre un PR hacia `main` que diga qué observaciones resuelve (`Resuelve R-01, R-02, R-03…`). Otro
   integrante lo revisa y lo aprueba antes de fusionarlo.
4. Marca aquí cada casilla a medida que la termines.

Prioridades: **[Lunes]** conviene tenerlo para la presentación · **[Si alcanza]** suma, pero no es imprescindible ·
**[Servidor]** necesita un cambio en la API que hace el equipo de sistema y AWS; tú lo muestras en la app.

## Resumen

| ID | Cambio | Prioridad | Dónde |
|---|---|---|---|
| R-01 | Corregir la configuración de las pruebas de integración | Lunes | `jest.integracion.config.js` |
| R-02 | Sacar la contraseña de demostración del repositorio | Lunes | `scripts/probar_contra_api.sh`, `__tests__/integracion/flujo_ev4.test.js` |
| R-03 | Colores e ícono institucionales, iguales a la web | Lunes | `src/util/formato.js`, `app.json`, `assets/` |
| R-04 | Hacer la demo con el APK (y dejar plan B) | Lunes | `app.json`, `movil/README.md` |
| R-05 | Mostrar la foto antes de Aprobar / Rechazar y avisar que el rechazo resta puntaje | Lunes | `src/pantallas/DetalleCompromiso.js` |
| R-06 | Pedir confirmación al marcar realizado, como el TUBO de la web | Lunes | `src/pantallas/DetalleCompromiso.js` |
| R-07 | Usar las mismas palabras que la web | Lunes | `Navegacion.js`, `Inicio.js`, `ListaCompromisos.js`, `TarjetaCompromiso.js`, `DetalleCompromiso.js` |
| R-08 | Pasar la app a `main` con un PR revisado | Lunes | GitHub |
| R-09 | Tasa de resolución en el inicio, como el TUBO de la web | Si alcanza | `src/pantallas/Inicio.js` |
| R-10 | Tarjeta vencida con fondo rojo, como la web | Si alcanza | `src/componentes/TarjetaCompromiso.js` |
| R-11 | Íconos reales en las pestañas | Si alcanza | `src/Navegacion.js` |
| R-12 | Botones «Ver en la web» y «¿Olvidaste tu contraseña?» | Si alcanza | `DetalleCompromiso.js`, `FotoProtegida.js`, `InicioSesion.js` |
| R-13 | Limitar «Opciones del servidor» | Si alcanza | `src/api/cliente.js`, `src/pantallas/InicioSesion.js` |
| R-14 | ESLint también sobre las pruebas | Si alcanza | `eslint.config.js` |
| R-15 | Actualizar documentación y capturas después de los cambios | Lunes | `docs/movil/`, `movil/README.md`, `README.md` |
| S-1 | «Mi cumplimiento» (% de la meta) en el inicio | Servidor | API `/resumen/` + `Inicio.js` |
| S-2 | Mostrar si el compromiso suma puntaje | Servidor | API + `TarjetaCompromiso.js`, `DetalleCompromiso.js` |
| S-3 | Poder tocar la cifra «Sin foto» | Servidor | API `/compromisos/` + `Inicio.js` |

## Qué se probó

| Prueba | Resultado |
|---|---|
| `npm ci` con el `package-lock.json` de la rama | Instala sin errores |
| `npm test` (unitarias y de pantalla) | **94 de 94** aprobadas |
| `npx expo export --platform android` | Compila (paquete Hermes de 2,1 MB) |
| `bash scripts/probar_contra_api.sh` (integración contra Django) | **0 de 17** tal como está en la rama; **17 de 17** con el ajuste de R-01 |
| `npx eslint src App.js index.js` | Sin errores |
| `npx eslint .` (incluye las pruebas) | 424 errores, todos en `__tests__/` y archivos de prueba (ver R-14) |

---

## Para el lunes

### R-01 · Corregir la configuración de las pruebas de integración [Lunes]

- [ ] Hecho

**Qué pasa.** `bash scripts/probar_contra_api.sh` falla las 17 pruebas con
`ReferenceError: window is not defined` en `src/api/almacen.web.js`. El preset `jest-expo/node` toma los archivos
`*.web.js` (los que existen para las capturas en el navegador), y en Node no hay `window`.

**Por qué importa.** `docs/movil/pruebas_app_movil.md` dice «17 de 17»; el profesor o cualquiera que clone el
repositorio no puede repetir ese resultado.

**Cambio** en `jest.integracion.config.js`: obligar a usar las versiones del teléfono de esos dos módulos.

```js
module.exports = {
  preset: 'jest-expo/node',
  testMatch: ['<rootDir>/__tests__/integracion/**/*.test.js'],
  setupFiles: ['<rootDir>/pruebas-utiles/integracion.setup.js'],
  testTimeout: 30000,
  // jest-expo/node resuelve los *.web.js (window.sessionStorage): se usan los del teléfono
  moduleNameMapper: {
    '^\\./almacen$': '<rootDir>/src/api/almacen.js',
    '^\\./archivo$': '<rootDir>/src/api/archivo.js',
  },
};
```

**Cómo comprobarlo.** `bash movil/scripts/probar_contra_api.sh` → 17 de 17 (lo probamos con este mismo cambio).

### R-02 · Sacar la contraseña de demostración del repositorio [Lunes]

- [ ] Hecho

**Qué pasa.** `scripts/probar_contra_api.sh` (línea 18) y `__tests__/integracion/flujo_ev4.test.js` (línea 14) traen
escrita la contraseña de las cuentas de demostración. Es la misma que hoy funciona en AWS y el repositorio es
público, así que cualquiera podría entrar a esas cuentas, también desde la app. Además, `movil/README.md` dice que no
hay contraseñas en el código.

**Cambio.**

- En el script, la base temporal no necesita una contraseña conocida: genera una al azar en cada ejecución.

  ```bash
  CLAVE="$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')"   # solo para esta base temporal
  ```

- En `flujo_ev4.test.js`, sin valor por defecto: que la prueba pida la variable.

  ```js
  const CLAVE = process.env.SGR_CLAVE_PRUEBAS;
  if (!CLAVE) throw new Error('Falta SGR_CLAVE_PRUEBAS (la define scripts/probar_contra_api.sh)');
  ```

**Cómo comprobarlo.** `git grep -n "Serena#" movil/` no encuentra nada y R-01 sigue dando 17 de 17.

> El equipo de sistema puede además cambiar la contraseña de las cuentas de demostración en AWS y ocultarla en la
> pantalla de acceso; si se hace, la nueva se entrega por interno, nunca en el repositorio.

### R-03 · Colores e ícono institucionales, iguales a la web [Lunes]

- [ ] Colores
- [ ] Ícono y pantalla de carga

**Qué pasa.** La app es azul (`#0b4f8a`) y la web usa el rojo institucional. Además, los estados no tienen los colores
del TUBO de la web, aunque el comentario de `src/util/formato.js` dice que sí: en la web **Pendiente es rojo y En
proceso es ámbar**; en la app Pendiente es ámbar y En proceso es azul. Y el ícono de la app es el de ejemplo de Expo
(la «A» azul con líneas de guía), no uno del SGR.

**Colores de la web** (`static/css/sgr.css`, bloque `:root`) para `COLORES` en `src/util/formato.js` (línea 11):

| Clave en la app | Hoy | Web | Variable de la web |
|---|---|---|---|
| `primario` | `#0b4f8a` | `#920000` | `--inst` |
| `primarioOscuro` | `#083a66` | `#6E0000` | `--inst-oscuro` |
| `fondo` | `#f2f5f9` | `#F4F4F4` | `--fondo` |
| `borde` | `#d8dee6` | `#D9D9D9` | `--linea` |
| `texto` | `#1d2733` | `#222222` | `--tinta` |
| `suave` | `#5b6b7c` | `#6B6B6B` | `--tinta-tenue` |
| `rojo` / `rojoFondo` | `#b42318` / `#fde8e6` | `#B3261E` / `#F9E8E7` | `--rojo` / `--rojo-fondo` |
| `ambar` / `ambarFondo` | `#9a5b00` / `#fff3d6` | `#9A5B00` / `#FBF1E1` | `--ambar` / `--ambar-fondo` |
| `verde` / `verdeFondo` | `#1a7f37` / `#e3f5e8` | `#2E7D4F` / `#E7F2EC` | `--verde` / `--verde-fondo` |
| `azulFondo` (avisos informativos) | `#e4eef9` | `#EAF1F8` (texto `#24486E`) | `--azul-fondo` / `--azul` |
| `gris` / `grisFondo` | `#6b7785` / `#eceff3` | `#4F4F4F` / `#ECECEC` | `--tinta-media` / `--linea-suave` |

**Estados como en el TUBO de la web** (`COLOR_ESTADO`, línea 30):

| Estado | Web | En la app |
|---|---|---|
| Ingresado | Gris (`#4F4F4F`; barra `#9E9E9E`) | `[gris, grisFondo]` |
| Pendiente | **Rojo** | `[rojo, rojoFondo]` |
| En proceso | **Ámbar** (borde `#C8892B`) | `[ambar, ambarFondo]` |
| Vencido | Rojo, como la tarjeta vencida | `[rojo, rojoFondo]` |
| Realizado | Verde | `[verde, verdeFondo]` |

Hoy `EN_PROCESO` usa `primario`; al pasar `primario` a rojo hay que cambiarlo a ámbar, si no quedaría igual que
Pendiente. Los colores de validación (`COLOR_VALIDACION`) ya coinciden con la web.

**`app.json`.** Cambiar los `backgroundColor` azules (líneas 13 y 26) por `#920000`, y el de la línea 9 por `#F4F4F4`.

**Ícono y pantalla de carga** (`assets/icon.png`, `splash-icon.png`, `android-icon-*.png`): uno propio y simple, por
ejemplo «SGR» en blanco sobre `#920000`. **No usar el logo oficial de la Municipalidad.**

**Cómo comprobarlo.** `npm test` sigue en verde; abrir la app y compararla con la web lado a lado; volver a tomar las
capturas de `docs/movil/capturas/` (hoy salen azules).

### R-04 · Hacer la demo con el APK (y dejar plan B) [Lunes]

- [ ] APK final instalado y probado en el teléfono de la demo
- [ ] Plan B listo

**Qué pasa.** Con Expo Go, la app se descarga desde el computador que está corriendo `npx expo start`. Si en la sala
falla la red o el computador, la app no abre. El APK instalado funciona solo: solo necesita el laboratorio de AWS
encendido.

**Cambio.**

- Compilar el APK **después** de los cambios de esta guía (`npm run android:apk`) e instalarlo en el teléfono o la
  tablet Android de la demo.
- En `app.json`, dentro de `android`, agregar `"versionCode": 2` y subirlo en cada APK nuevo, para que el teléfono lo
  instale como actualización.
- En `movil/README.md`, aclarar que en iPhone Expo Go necesita el computador encendido y en la misma red (o
  `--tunnel`), así que queda como plan B.

**Cómo comprobarlo.** Con el laboratorio encendido y el computador apagado, el APK inicia sesión con `bcastillo`, sube
una foto y la marca realizada.

### R-05 · Mostrar la foto antes de Aprobar / Rechazar y avisar que el rechazo resta puntaje [Lunes]

- [ ] Hecho

**Qué pasa.** En `DetalleCompromiso.js` la sección «Revisión de la evidencia», con los botones Aprobar y Rechazar
(línea 144), está **antes** que «Evidencias» (línea 190). En el teléfono, el coordinador ve los botones primero y la
foto más abajo: puede aprobar sin haberla visto. En la web, la bandeja muestra la miniatura en la misma fila que los
botones.

**Cambio.**

- Poner la sección de revisión **después** de «Evidencias» (o mostrar la foto dentro de la misma sección).
- Al rechazar, repetir el aviso de la web (`templates/gestion/actividad_ver.html`): **«La actividad dejará de sumar
  puntaje.»** Por ejemplo, bajo el campo del motivo.
- Si el compromiso no tiene fotos (`c.evidencias.length === 0`), pedir confirmación antes de aprobar:
  `Alert.alert('¿Aprobar sin foto?', 'Este compromiso no tiene evidencia.', …)`.

**Cómo comprobarlo.** Ajustar `__tests__/aprobaciones_tablet.test.js` si alguna prueba depende del orden, y agregar
una prueba para la confirmación sin foto.

### R-06 · Pedir confirmación al marcar realizado, como el TUBO de la web [Lunes]

- [ ] Hecho

**Qué pasa.** En la web, al llevar una tarjeta a «Realizado» se pregunta antes (`templates/gestion/agenda.html`). En la
app, «Marcar realizado» (`DetalleCompromiso.js`, línea 246) cambia el estado de inmediato, sin preguntar.

**Cambio.** Antes de `mover('REALIZADO')`, un `Alert.alert` con los mismos textos de la web:

- Título: **«¿Marcar AC-2026-000093 como realizada?»** (con el folio del compromiso)
- Texto: **«La solicitud se cierra con la fecha de hoy y suma a la tasa de resolución.»**
- Botones: «Cancelar» y **«Sí, realizada»**
- Si aún no tiene fotos, agregar: «Todavía no tiene foto de evidencia.»

Para «Vencido», la web pregunta **«¿Pasar AC-… a «Vencido»?»**, con el texto «La fecha de compromiso pasó sin que se
realizara. El cambio queda en el historial de la solicitud.» y el botón «Sí, vencida». El campo «Observación» de la
app sirve como la «respuesta al vecino» o el «motivo del atraso» que pide la web.

**Cómo comprobarlo.** Una prueba en `__tests__/compromisos.test.js` que toque «Marcar realizado», confirme y vea
«Realizado»; y otra que cancele y vea que no se llamó a la API.

### R-07 · Usar las mismas palabras que la web [Lunes]

- [ ] Hecho

**Qué pasa.** La misma acción se llama distinto en la web y en la app:

| Concepto | Web | App hoy |
|---|---|---|
| Menú o pestaña | «Validación» | «Por aprobar» |
| Botón | «Validar» | «Aprobar» |
| Corregido tras un rechazo | «Corregida tras un rechazo · se pidió: …» | «Corregido · por validar» |
| Estados de la validación | «Por validar», «Validada», «Rechazada» | Los mismos (vienen del servidor) |

**Propuesta** (confirmarla en el equipo antes de cambiar):

- Pestaña y título: **«Validación»**, como el menú de la web.
- Tarjeta del inicio: **«Por validar»**, con el detalle «Compromisos con foto que esperan tu revisión».
- Botones: **«Aprobar»** y **«Rechazar»**, la palabra que usa el profesor. El equipo de sistema cambia el botón
  «Validar» de la web a «Aprobar» para que las dos digan lo mismo.
- Insignia: **«Corregido tras un rechazo»**.
- Lista vacía: «No hay compromisos por validar».

**Dónde.** `src/Navegacion.js` (líneas 57 y 114), `src/pantallas/Inicio.js` (líneas 82 y 83),
`src/pantallas/ListaCompromisos.js` (línea 207), `src/componentes/TarjetaCompromiso.js` (línea 49) y
`src/pantallas/DetalleCompromiso.js` (línea 121). Las pruebas que buscan esos textos se ajustan junto con el cambio.

### R-08 · Pasar la app a `main` con un PR revisado [Lunes]

- [ ] PR abierto
- [ ] Revisado por otro integrante y fusionado

**Qué pasa.** La app solo está en la rama `claude/project-thread-rf0stw`. El enlace del repositorio que va en el
informe apunta a `main`, donde todavía no está.

**Cambio.** Abrir el PR hacia `main` con los cambios de esta guía y la lista de observaciones resueltas, pedir la
revisión de otro integrante y fusionarlo **antes del lunes**.

### R-15 · Actualizar documentación y capturas después de los cambios [Lunes]

- [ ] Hecho

- `docs/movil/pruebas_app_movil.md`:
  - resultados nuevos (integración 17 de 17 con R-01, ESLint con R-14);
  - estas observaciones en «Problemas encontrados y corregidos»;
  - lista de la sección 5 completada en el teléfono real.
- `docs/movil/capturas/`: volver a tomarlas después de R-03, R-05 y R-07.
- `movil/README.md`: enlace del APK nuevo y la aclaración de R-04.
- `README.md` de la raíz: la fila «App móvil» dice «Falta la prueba en un dispositivo físico»; actualizarla después
  de probar en el teléfono de la demo.

---

## Si alcanza el tiempo

### R-09 · Tasa de resolución en el inicio, como el TUBO de la web [Si alcanza]

- [ ] Hecho

**Qué pasa.** El TUBO de la web muestra «Realizadas N · Tasa de resolución X % · meta habitual 80 %», en verde desde
80 %, ámbar desde 48 % y rojo bajo eso. La app no la muestra. **No necesita cambios en el servidor**: se calcula con
lo que ya entrega `/resumen/`.

**Cambio.** En `src/pantallas/Inicio.js`, una cifra más:

```js
const realizados = (c.por_estado && c.por_estado.REALIZADO) || 0;
const tasa = c.total ? Math.round((realizados * 100) / c.total) : 0;
const coloresTasa = tasa >= 80 ? [COLORES.verde, COLORES.verdeFondo]
  : tasa >= 48 ? [COLORES.ambar, COLORES.ambarFondo] : [COLORES.rojo, COLORES.rojoFondo];
// <Cifra titulo="Tasa de resolución" valor={`${tasa} %`} colores={coloresTasa} … />
```

### R-10 · Tarjeta vencida con fondo rojo, como la web [Si alcanza]

- [ ] Hecho

**Qué pasa.** En la web, la tarjeta vencida tiene borde izquierdo rojo de 5 px, borde `#E3A9A5` y **fondo rojo claro**
(`#F9E8E7`). En la app solo tiene el borde izquierdo (`TarjetaCompromiso.js`, línea 66).

**Cambio.**
`vencida: { borderLeftWidth: 5, borderLeftColor: COLORES.rojo, borderColor: '#E3A9A5', backgroundColor: COLORES.rojoFondo }`.

### R-11 · Íconos reales en las pestañas [Si alcanza]

- [ ] Hecho

**Qué pasa.** Las pestañas muestran letras en círculos (I, C, ✓, U), dibujadas por `Icono` en `src/Navegacion.js`
(línea 86). La web usa íconos de Bootstrap Icons.

**Cambio.** `npx expo install @expo/vector-icons` (funciona en Expo Go, no necesita compilar de nuevo) y usar íconos
parecidos a los de la web:

| Pestaña | Ionicons |
|---|---|
| Inicio | `home-outline` |
| Compromisos | `list-outline` |
| Validación | `checkmark-done-outline` |
| Cuenta | `person-circle-outline` |

### R-12 · Botones «Ver en la web» y «¿Olvidaste tu contraseña?» [Si alcanza]

- [ ] Hecho

**Qué pasa.**

- La API entrega `url_web` en cada compromiso y la app no lo usa. Para los PDF, la app dice «se abre desde la web»
  (`FotoProtegida.js`, línea 20), pero no da cómo abrirla.
- En el inicio de sesión dice «Recupérala desde la web del SGR» (`InicioSesion.js`, línea 119), sin enlace.

**Cambio.**

- En el detalle, un botón secundario «Ver en la web»: `Linking.openURL(c.url_web)`.
- En el inicio de sesión, un enlace a la página de recuperación de la web. Se arma con la dirección del servidor sin
  `/api/v1`, por ejemplo `https://3.211.71.204/recuperar/`.

### R-13 · Limitar «Opciones del servidor» [Si alcanza]

- [ ] Hecho

**Qué pasa.** `normalizarServidor` (`src/api/cliente.js`, línea 34) acepta cualquier dirección, incluso `http://`
sin cifrar. Alguien podría hacer que un teléfono apunte a un servidor falso y capturar contraseñas. Como la IP elástica
de AWS no cambia, la opción casi no hace falta.

**Cambio** (una de las dos):

- mostrar «Opciones del servidor» solo en desarrollo (`__DEV__`), no en el APK; o
- aceptar solo direcciones `https://` y mostrar un aviso si no lo es.

### R-14 · ESLint también sobre las pruebas [Si alcanza]

- [ ] Hecho

**Qué pasa.** `npx eslint .` marca 424 errores, todos en archivos de prueba:

- `jest`, `describe`, `expect`, `Buffer` y `__dirname` «no definidos»;
- dos `import/namespace` en `__tests__/fotos_formato.test.js`.

El código de la app (`src/`) está limpio.

**Cambio.** En `eslint.config.js`, una sección para las pruebas con los globales de Jest y de Node. Agrega el paquete
con `npm install -D globals`:

```js
const globals = require('globals');
// …
{
  files: ['__tests__/**/*.js', 'pruebas-utiles/**/*.js', 'jest.setup.js'],
  languageOptions: { globals: { ...globals.jest, ...globals.node } },
},
```

Con esa sección quedan 2 de los 424 (lo probamos). Esos 2 se resuelven leyendo el simulador con
`jest.requireMock('expo-image-manipulator').__contexto` en vez de `Manipulador.__contexto`.

---

## Coordinado con el servidor (lo agrega el equipo de sistema y AWS; tú lo muestras)

Estos tres necesitan datos que hoy la API no entrega. Los nombres de los campos son una **propuesta**: se confirman
cuando el cambio esté publicado en AWS, y te avisamos.

### S-1 · «Mi cumplimiento» (% de la meta) en el inicio [Servidor]

- [ ] Servidor publicado
- [ ] App

**Por qué.** Es la cifra principal del SGR. El tablero de la web la muestra arriba: «Mi cumplimiento», con el mínimo
exigido y el tope, y para quien ve al equipo, «Resultado del equipo» con lo esperado al día. Ayuda a la parte de la
presentación «dónde se visualizan los resultados y métricas».

**Propuesta para `GET /resumen/`:**

```json
"cumplimiento": {
  "porcentaje": 72.5,
  "minimo": 70,
  "tope": 120,
  "esperado_al_dia": 68.2,
  "color": "verde",
  "sin_metas": false
}
```

**En la app.** Una tarjeta grande en el inicio, con el mismo color que en la web.

### S-2 · Mostrar si el compromiso suma puntaje [Servidor]

- [ ] Servidor publicado
- [ ] App

**Por qué.** La bandeja de validación de la web tiene la columna «Puntaje: Suma / No suma», y al rechazar advierte que
la actividad deja de sumar.

**Propuesta.** Un campo `puntua` (`true` o `false`) en cada compromiso.

**En la app.** Una insignia «Suma puntaje» o «No suma» en la tarjeta y en el detalle.

### S-3 · Poder tocar la cifra «Sin foto» [Servidor]

- [ ] Servidor publicado
- [ ] App

**Por qué.** En el inicio, «Sin foto» es la única cifra que no abre su lista, porque la API no tiene ese filtro.

**Propuesta.** Filtro `evidencia=sin` en `GET /compromisos/`.

**En la app.** `onPress={() => irA({ evidencia: 'sin' })}` en esa cifra, y un chip «Sin foto» en la lista.

---

## Antes de entrar a la sala (lunes)

- [ ] Laboratorio de AWS encendido al menos 10 minutos antes; `https://3.211.71.204` abre en el teléfono.
- [ ] APK final instalado (R-04); sesión iniciada con `bcastillo` en el teléfono y `emunoz` en la tablet o la web.
- [ ] Una foto con sentido preparada para la demo (un afiche, un escaño, un pasaje), nunca de personas reales.
- [ ] Recorrido ensayado dentro del tiempo:
  1. subir la foto y marcar realizado;
  2. aprobar desde la app o la web;
  3. mostrar «Validada por …».
- [ ] Plan B: Expo Go en el iPhone con el computador encendido, o la web desde el navegador del teléfono.
