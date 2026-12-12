# SGR La Serena · app móvil (Android, iPhone y tablet)

App del SGR para el trabajo en terreno: el **funcionario** ve sus compromisos, **toma o elige la foto de evidencia**,
la sube y marca el compromiso realizado; la **coordinación** (y el delegado) revisa la foto y **aprueba o rechaza** con
motivo. Consume la API REST `/api/v1/` del servidor (ver [`docs/movil/notas_app_movil.md`](../docs/movil/notas_app_movil.md)).

Un solo código en **React Native con Expo SDK 58** (JavaScript), como recomienda el instructivo:

| Dispositivo | Cómo se ve |
|---|---|
| Teléfono Android o iPhone | Pestañas abajo (Inicio · Compromisos · Por aprobar · Cuenta); el detalle se abre encima |
| Tablet Android o iPad (≥ 768 px de ancho, vertical u horizontal) | La lista a la izquierda y el detalle a la derecha, sin cambiar de pantalla; cifras del inicio en 3 o 4 columnas |

Capturas: [`docs/movil/capturas/`](../docs/movil/capturas/) (01 a 07 teléfono · 08 a 12 tablet).

## Pantallas

| # | Pantalla | Quién | Llamadas |
|---|---|---|---|
| 1 | Inicio de sesión (usuario o correo; «Opciones del servidor» si cambia la IP del laboratorio) | Todos | `POST /sesion/` |
| 2 | Inicio: nombre, rol, delegación, período y números (tocar una cifra abre la lista filtrada) | Todos | `GET /resumen/` |
| 3 | Compromisos: búsqueda, filtros (vencidos, esta semana, estado, rechazados, solo míos, delegación) y páginas | Todos | `GET /compromisos/` |
| 4 | Detalle: datos, fotos, historial; **Tomar foto** / **Galería**, **Marcar realizado**, mover a otro estado | Responsable | `GET /compromisos/{id}/`, `POST …/evidencias/`, `POST …/estado/` |
| 5 | Por aprobar: compromisos con foto, «Todas», «corregido»; **Aprobar** o **Rechazar** con motivo | Coordinación y delegados | `GET /aprobaciones/`, `POST …/aprobacion/` |
| 6 | Cuenta y cerrar sesión (invalida el token en el servidor) | Todos | `DELETE /sesion/` |

Los botones se muestran según `usuario.puede` y `permisos` del servidor, que de todas formas vuelve a validar todo.

## Ejecutar

Requisitos: Node.js 20 o superior (probado con 22) y la app **Expo Go** (SDK 58) en el teléfono o la tablet.

```bash
cd movil
npm install
npx expo start          # escanear el QR con Expo Go (Android) o con la cámara (iPhone/iPad)
```

Por defecto usa la API publicada `https://3.211.71.204/api/v1`. Para otro servidor:

- en la app: **Opciones del servidor** en la pantalla de inicio de sesión (se guarda en el teléfono), o
- al iniciar: `EXPO_PUBLIC_SGR_API=http://192.168.1.10:8000/api/v1 npx expo start` (servidor local en la misma red;
  el emulador de Android llega a tu computador en `10.0.2.2`).

**Expo Go exige iniciar sesión:** la versión actual de Expo Go no abre proyectos de un computador sin cuenta. Inicia
sesión con la **misma cuenta de Expo** en Expo Go (pestaña de perfil) y en el computador (`npx expo login`). Con
`npx expo start --lan` el teléfono debe estar en la misma Wi-Fi (en Windows, la red como «Privada» o permitir Node.js
en el Firewall); con `--tunnel` funciona desde cualquier red.

### Instalar como app (APK para Android y tablets Android)

```bash
npx eas-cli@latest login                   # cuenta gratuita de Expo
npx eas-cli@latest init                    # solo la primera vez: crea el proyecto y agrega extra.eas.projectId a app.json
npm run android:apk                        # eas build -p android --profile preview → enlace para descargar el .apk
```

La compilación tarda 10 a 20 minutos en la nube de Expo y entrega un enlace y un QR. En el teléfono o la tablet:
descargar el `.apk`, permitir «instalar apps de esta fuente», tocar «Instalar» (y «Instalar de todas formas» si aparece
Play Protect, porque no viene de Play Store). La app queda con su ícono «SGR La Serena» y funciona sin Expo Go ni el
computador; solo necesita el laboratorio de AWS encendido. La llave de firma la guarda Expo en la cuenta del equipo.

APK final para la presentación: **1.2.0** (versionCode 3, 12-12-2026, `main` 3fca943, con «Mi cumplimiento», puntaje y
«Sin foto»): https://expo.dev/artifacts/eas/uJm81NTvIP90Y2hvfIoucho2vJwn2RdmnhDzQ31aSL4.apk. Se instala encima del
anterior (misma llave de firma).

Primer APK 1.0.0 (11-12-2026): https://expo.dev/artifacts/eas/XWJT3e4UPsM_DP9ANOxAi4HhTV-AepZWtimqonjPf3c.apk

**Para la presentación se usa el APK** (R-04): funciona solo, sin el computador ni la red de la sala; solo necesita el
laboratorio de AWS encendido. Cada APK nuevo sube `android.versionCode` en `app.json` (hoy **3**, versión 1.2.0) para
que el teléfono lo instale como actualización de la anterior.

**Plan B:** Expo Go en el iPhone. Ahí la app se descarga desde el computador que corre `npx expo start`, así que
necesita ese computador encendido y en la misma red (o `--tunnel`), además de la misma cuenta de Expo en los dos. Si
todo falla, la demostración de aprobación se hace en la web desde el navegador del teléfono.

iPhone/iPad: Expo Go basta para la demostración. Para instalarla como app propia (`npm run ios:build`) se necesita una
cuenta de Apple Developer (USD 99 al año) o un Mac con Xcode.

## Pruebas

```bash
npm test                     # 128 pruebas unitarias y de pantalla (Jest + React Native Testing Library)
npm run test:cobertura       # lo mismo con cobertura (≈ 96 % de líneas)
npm run lint                 # ESLint sobre la app y las pruebas
bash scripts/probar_contra_api.sh   # 17 pruebas de integración contra la API real de Django (base temporal de demostración)
npx expo lint                # ESLint de Expo
```

- **Unitarias** (`__tests__/cliente.test.js`, `fotos_formato.test.js`): token y cabeceras, cada error de la API,
  sin conexión, tiempo agotado, 502, multipart de la foto, reducción a 1600 px, permisos de cámara.
- **De pantalla** (`sesion.test.js`, `compromisos.test.js`, `aprobaciones_tablet.test.js`): la app completa contra
  un servidor falso (`pruebas-utiles/servidorFalso.js`), en teléfono (390 × 844) y tablet (1180 × 820).
- **Integración** (`__tests__/integracion/flujo_ev4.test.js`): el cliente de la app contra Django con una base nueva:
  guion de la demostración EV4 completo (subir foto real, marcar realizado, aprobar, rechazar y corregir) y los
  errores reales del servidor. El script usa `PYTHON` (por defecto `.venv/bin/python` del repositorio).

Detalle de los casos y resultados: [`docs/movil/pruebas_app_movil.md`](../docs/movil/pruebas_app_movil.md).

## Estructura

```
movil/
├── App.js                      proveedores (sesión, márgenes seguros) y navegación
├── app.json · eas.json         nombre, íconos, permisos de cámara/fotos, tablets, perfiles de compilación
├── src/
│   ├── api/cliente.js          todas las llamadas de la API y el manejo de errores
│   ├── api/fotos.js            cámara/galería y reducción de la foto (< 2 MB)
│   ├── api/almacen.js          token en expo-secure-store (Keychain / Keystore)
│   ├── sesion/Sesion.js        quién está conectado; vuelve al inicio de sesión ante un 401
│   ├── Navegacion.js           pestañas y pilas (React Navigation)
│   ├── pantallas/              InicioSesion, Inicio, ListaCompromisos, DetalleCompromiso, Cuenta
│   ├── componentes/            tarjeta del TUBO, foto protegida por token, botones y avisos
│   └── util/                   formatos, teléfono/tablet, carga de datos
├── __tests__/                  pruebas (integración en __tests__/integracion/)
├── pruebas-utiles/             servidor falso, foto de prueba y entorno de integración
└── scripts/probar_contra_api.sh
```

Los archivos `*.web.js` existen solo para generar las capturas desde un navegador; la app es la de Android/iOS.

## Seguridad

- El token se guarda solo en `expo-secure-store`; la contraseña nunca se guarda ni se escribe en registros.
- Siempre HTTPS hacia AWS (sin `usesCleartextTraffic` ni fijación de certificado: Let's Encrypt se renueva solo).
- Las fotos se piden con la cabecera `Authorization`; sin token el servidor responde 401.
- Ante un 401 (token vencido, revocado o contraseña cambiada) la app borra el token y vuelve al inicio de sesión.
- No hay usuarios ni contraseñas en el código de la app.
