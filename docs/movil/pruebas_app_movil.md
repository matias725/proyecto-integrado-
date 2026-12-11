# Plan y resultados de pruebas · app móvil (EV4)

App: [`movil/`](../../movil/README.md) · React Native con Expo SDK 58 · Android, iPhone y tablet.
Responde al checklist de la sección 7 de [`notas_app_movil.md`](notas_app_movil.md) y al punto de la EV4
*«carga de evidencias asociadas a un compromiso y el proceso de aprobación por parte del coordinador»*.

## 1. Estrategia

| Nivel | Qué prueba | Herramienta | Archivo | Casos |
|---|---|---|---|---|
| Unitario | Cliente de la API (token, cabeceras, cada error, sin conexión, tiempo agotado, multipart, solo https), foto (permisos, cancelar, reducción a 1600 px), formatos, tasa de resolución, cumplimiento y semáforo, ventanas de confirmación | Jest | `movil/__tests__/cliente.test.js` (36), `fotos_formato.test.js` (29), `confirmar.test.js` (4) | 69 |
| Pantalla (componentes) | La app completa renderizada contra un servidor falso con la forma exacta de la API: lo que ve y toca la persona, en teléfono (390 × 844) y tablet (1180 × 820) | Jest + React Native Testing Library 14 (`userEvent`) | `movil/__tests__/sesion.test.js` (14), `compromisos.test.js` (24), `aprobaciones_tablet.test.js` (21) | 59 |
| Integración | El mismo cliente de la app contra **la API real de Django** con una base nueva de demostración: guion EV4 completo y errores reales del servidor | Jest (Node) + `manage.py runserver` | `movil/__tests__/integracion/flujo_ev4.test.js` · `movil/scripts/probar_contra_api.sh` | 17 |
| Compilación | El código empaqueta para Android e iOS (Hermes) | `npx expo export --platform android --platform ios` | — | 2 |
| Estático | Reglas de React y Expo, también sobre las pruebas (R-14) | `npm run lint` (`eslint .`) | `movil/eslint.config.js` | — |
| Visual | Capturas reales de la app funcionando contra Django (versión web de la misma app, tamaños de teléfono y tablet) | Playwright + Chromium | `docs/movil/capturas/` | 12 |

Las pruebas del servidor (`pruebas/test_api_movil.py`, Django) siguen cubriendo la API por su lado; estas pruebas
comprueban que **la app** la usa bien y que muestra cada respuesta.

## 2. Casos (checklist del instructivo → pruebas)

| ID | Caso | Esperado | Prueba | Resultado |
|---|---|---|---|---|
| APP-01 | Inicio de sesión correcto | Entra al inicio con nombre, rol y números; guarda solo el token | `sesion` «inicio correcto…», `cliente` «guarda solo el token», integración «funcionario: inicia sesión…» | ✅ |
| APP-02 | Contraseña incorrecta | Mensaje del servidor; borra la clave escrita | `sesion` «contraseña incorrecta…», `cliente` HTTP 401, integración 401 | ✅ |
| APP-03 | Cuenta bloqueada / desactivada / límite por IP | Mensaje del servidor (423, 403, 429) | `sesion` «cuenta bloqueada», `cliente` test.each | ✅ |
| APP-04 | Campos vacíos | Aviso sin llamar al servidor | `sesion`, `cliente` | ✅ |
| APP-05 | Reabrir con token guardado | Entra directo (`GET /yo/`) | `sesion` «al reabrir…» | ✅ |
| APP-06 | Token vencido o revocado | Vuelve al inicio de sesión con aviso | `sesion` «token vencido…», «sesión revocada…» | ✅ |
| APP-07 | Lista con filtros y búsqueda | Filtros y `q` llegan a la API; vencidos en rojo; quitar filtro | `compromisos` «muestra folio…», «filtro Vencidos…», «búsqueda…», «desde las cifras…»; integración «la lista trae solo sus compromisos…» | ✅ |
| APP-08 | Subir foto con la cámara | Vista previa, descripción, «Evidencia adjuntada.», la foto aparece | `compromisos` «tomar foto, revisarla y subirla»; integración «sube una foto real» | ✅ |
| APP-09 | Subir desde la galería / descartar / cancelar | Sin subida al descartar; sin error al cancelar | `compromisos` «descartar…», «cancelar la cámara…» | ✅ |
| APP-10 | Foto grande se reduce | 4000 px → 1600 px JPG; una pequeña no se agranda | `fotos_formato`; integración «más de 2 MB sin reducir: 400» | ✅ |
| APP-11 | Sin permiso de cámara o galería | Mensaje para activarlo en ajustes | `fotos_formato`, `compromisos` | ✅ |
| APP-12 | Formato no permitido / período cerrado / sin permiso | Mensaje del servidor visible; la foto se conserva para reintentar | `compromisos` «archivo rechazado…», «período cerrado…»; integración «no es imagen aunque se llame .jpg» | ✅ |
| APP-13 | Marcar realizado | `POST /estado/` con observación; queda «Realizado»; repetir → 409 | `compromisos` «marcar realizado…»; integración «marca realizado; repetirlo 409» | ✅ |
| APP-14 | «Vencido» con un compromiso a tiempo | El servidor lo rechaza y se muestra el motivo | `compromisos` «mover a Vencido…» | ✅ |
| APP-15 | Bandeja por aprobar con fotos | Lista con responsable y marca «corregido»; «Todas» y delegación | `aprobaciones_tablet` «lista…», «Todas…», «bandeja vacía»; integración «aparece en Por aprobar» | ✅ |
| APP-16 | Aprobar | Queda «Validada» con quién y cuándo | `aprobaciones_tablet` «aprobar…»; integración «lo aprueba» | ✅ |
| APP-17 | Rechazar sin motivo y con motivo | Sin motivo: aviso sin llamar; con motivo: «Rechazada» | `aprobaciones_tablet` «rechazar sin motivo…»; integración «rechazo con motivo, corrección…» | ✅ |
| APP-18 | Doble toque en «Aprobar» | El segundo responde «ya fue aprobado»; la app recarga y no se cae | `aprobaciones_tablet` «doble toque…»; integración «aprobar dos veces: 409» | ✅ |
| APP-19 | Corrección tras rechazo | El funcionario ve el motivo, sube otra foto, vuelve como «corregido» | `compromisos` «compromiso rechazado…»; integración «rechazo con motivo, corrección…» | ✅ |
| APP-20 | Alcance | Otra funcionaria no ve el compromiso (404); el funcionario y el consultor no aprueban (403) | integración «otra funcionaria…», «funcionario no puede aprobar», «consultor…»; `aprobaciones_tablet` «404» y «403 propio» | ✅ |
| APP-21 | Cerrar sesión | `DELETE /sesion/`; el token deja de servir (401) y se borra del teléfono | `sesion` «cerrar sesión…»; integración «cerrar sesión invalida el token» | ✅ |
| APP-22 | Sin conexión o servidor apagado | Aviso claro y «Reintentar»; la app no se cierra; corte a los 20 s | `sesion` «sin conexión al abrir…», `compromisos` «error de conexión en la lista», `cliente` «tiempo agotado» y 502 | ✅ |
| APP-23 | Foto protegida | Se pide con `Authorization`; sin token el servidor responde 401 | `aprobaciones_tablet` «aprobar» (source con cabecera); integración «se descarga solo con el token» | ✅ |
| APP-24 | Tablet | Lista y detalle lado a lado; acciones desde el panel derecho; la bandeja se actualiza al aprobar; 4 columnas de cifras | `aprobaciones_tablet` «tablet» (4 casos) | ✅ |
| APP-25 | Teléfono | Sin vista dividida; 2 columnas de cifras | `aprobaciones_tablet` «teléfono…» | ✅ |
| APP-26 | Cambiar la dirección del servidor | Se guarda y se prueba la conexión (`GET /`) | `sesion` «opciones del servidor…», `cliente` «cambiarServidor…» | ✅ |
| APP-27 | Confirmar antes de marcar realizado o vencido (R-06) | Ventana con el folio y los textos del TUBO; «Cancelar» no llama al servidor; sin foto lo advierte | `compromisos` «marcar realizado pide confirmación…», «con foto, la confirmación no menciona…», «pasar a «Vencido» pide confirmación…»; `confirmar` (4) | ✅ |
| APP-28 | Foto antes de decidir y aviso de puntaje (R-05) | Evidencias arriba de Aprobar / Rechazar; al rechazar se avisa que deja de sumar puntaje; aprobar sin foto pide confirmación | `aprobaciones_tablet` «la foto aparece antes que los botones…», «al rechazar avisa que… puntaje», «aprobar sin foto pide confirmación…» | ✅ |
| APP-29 | Tasa de resolución (R-09) | Realizados / total con los colores de la web (≥ 80 verde, ≥ 48 ámbar, si no rojo) | `fotos_formato` «tasa de resolución (como el TUBO de la web)»; `sesion` «inicio correcto…» (tarjeta de la tasa) | ✅ |
| APP-30 | Enlaces a la web (R-12) | «Ver en la web», PDF que abre en la web y «¿Olvidaste tu contraseña?» con la dirección del servidor | `compromisos` ««Ver en la web» abre la ficha…»; `sesion` «¿Olvidaste tu contraseña?…»; `cliente` «direccionWeb arma páginas…» | ✅ |
| APP-31 | Servidor solo https en la app instalada (R-13) | `http://` se rechaza con aviso; en desarrollo se permite | `cliente` «en la app instalada solo acepta https:// (R-13)» | ✅ |
| APP-32 | «Mi cumplimiento» en el inicio (S-1) | Funcionario: porcentaje, mínimo, tope y lo esperado al día con el semáforo de la web; delegado o coordinación: «Resultado del equipo» | `fotos_formato` «cumplimiento del resumen…» (9); `sesion` «inicio correcto…», «coordinación sin metas propias…»; integración «funcionario: inicia sesión…» y «coordinadora…» | ✅ |
| APP-33 | Si el compromiso suma puntaje (S-2) | Insignia «Suma» (verde) o «No suma» (gris) en la tarjeta, el detalle y junto a Aprobar / Rechazar; sin el campo no se muestra | `aprobaciones_tablet` «insignia «Suma» / «No suma»…», «servidor anterior sin «puntua»…»; integración «la lista trae…» | ✅ |
| APP-34 | Tocar «Sin foto» (S-3) | La lista se abre con `evidencia=sin`; el chip «Sin foto» lo quita; el total coincide con el resumen | `compromisos` «tocar la cifra «Sin foto»…»; integración «la lista trae…» | ✅ |

## 3. Ejecución

```bash
cd movil && npm install
npm test                              # unitarias y de pantalla
npm run test:cobertura
bash scripts/probar_contra_api.sh     # integración contra Django (desde movil/ o la raíz)
npm run lint                          # ESLint sobre la app y las pruebas
```

Resultado del 11-12-2026, después de la revisión del equipo (R-01 a R-15) y de los datos nuevos del servidor `ev4-4.1.0` (S-1 a S-3) (Node 22, Expo SDK 58, React Native 0.88, Django 5.2 con SQLite y datos de demostración):

| Conjunto | Exitosas | Fallidas | No ejecutadas |
|---|---|---|---|
| Unitarias y de pantalla (`npm test`) | 128 | 0 | 0 |
| Integración contra la API real (servidor `ev4-4.1.0`, PR #9) | 17 | 0 | 0 |
| Compilación Android + iOS | 2 | 0 | 0 |
| ESLint (app y pruebas) | sin errores ni advertencias | | |

Cobertura de `npm run test:cobertura`: **96 % de líneas, 94 % de instrucciones, 83 % de ramas** del código de la app.

**Dispositivos reales (11-12-2026):** la app se abrió en un **iPhone con Expo Go** (empaquetado iOS completo desde el
computador del equipo, inicio de sesión contra AWS una vez encendido el laboratorio) y se compiló el **APK de Android
en EAS** (perfil `preview`) para instalarla como app propia en una **tablet Android**. Queda por completar en el
dispositivo la lista de la sección 5. La demostración del lunes se hace con el APK (R-04) y Expo Go en el iPhone queda como plan B.

| Hallazgo en dispositivo real | Causa | Solución |
|---|---|---|
| Expo Go: «You need to be signed in to Expo Go and Expo CLI» | Expo Go exige cuenta para abrir proyectos del computador | Misma cuenta de Expo en Expo Go y en `npx expo login` (documentado en `movil/README.md`) |
| El botón «Ingresar» quedaba cargando | Laboratorio de AWS apagado (la API no respondía) | Encender el laboratorio; la app corta a los 20 s con el aviso «Revisa tu conexión o si el laboratorio está encendido» |

## 4. Problemas encontrados y corregidos

| Problema | Causa | Corrección |
|---|---|---|
| Las cifras del inicio quedaban en una sola columna en el teléfono | El cálculo del ancho no descontaba el relleno de la sección | Se descuentan márgenes y relleno; prueba «teléfono: … 2 columnas» |
| «Validada por … el —» en compromisos validados sin fecha | Datos de demostración con `validada_en` vacío | La fecha se muestra solo si existe |
| ESLint: `setState` dentro de efectos y dependencias no literales | Reglas nuevas de React 19 | Estado ajustado durante el render para los filtros de la ruta y `useCarga` con función estable |
| Integración: 0 de 17 en la revisión del equipo (R-01) | Con `jest-expo/node` se cargaban `almacen.web.js` y `archivo.web.js` | `jest.integracion.config.js` fuerza los módulos del teléfono; 17 de 17 |
| Contraseña de demostración escrita en el repositorio (R-02) | Script de integración con clave fija | Clave al azar en cada ejecución (`secrets.token_urlsafe`), sin valor por defecto |
| La app no se parecía a la web (R-03, R-07, R-10, R-11) | Paleta azul y palabras propias | Rojo institucional `#920000`, estados del TUBO, «Validación», «Por validar», «Corregido tras un rechazo», vencidas en rojo claro e íconos reales |
| Se podía aprobar sin ver la foto (R-05) | Botones arriba de las evidencias | Evidencias primero, aviso de puntaje al rechazar y confirmación si no hay foto |
| Un toque movía el estado sin preguntar (R-06) | Sin confirmación | Ventana con el folio y los textos de la web; «Vencido» en rojo |
| Faltaban la tasa de resolución y enlaces a la web (R-09, R-12) | No estaban en la app | Tarjeta «Tasa de resolución», «Ver en la web», PDF en la web y recuperar contraseña |
| Se podía apuntar la app a un servidor `http://` (R-13) | Sin validación | Solo `https://` en la app instalada |
| ESLint no revisaba las pruebas (R-14) | Globales de Jest sin declarar | Configuración para `__tests__` con globales de Jest y Node; `npm run lint` sin errores |

## 5. Antes de la presentación (en el dispositivo real)

- [ ] Laboratorio de AWS encendido: `https://3.211.71.204/api/v1/` responde.
- [ ] Expo Go (SDK 58) instalado o APK instalado; sesión iniciada con `bcastillo` en el teléfono y `emunoz` en la web o tablet.
- [ ] Tomar una foto con sentido (un afiche, un escaño, un pasaje) y subirla; marcar realizado.
- [ ] Aprobar desde la app o desde la web (menú Validación) y mostrar «Validada» con quién y cuándo.

## 6. Capturas

| Archivo | Qué muestra |
|---|---|
| `capturas/01-telefono-inicio-sesion.png` | Inicio de sesión |
| `capturas/02-telefono-inicio-funcionario.png` | Inicio del funcionario con «Mi cumplimiento» y sus números |
| `capturas/03-telefono-mis-compromisos.png` | Mis compromisos con búsqueda, filtros y vencidos en rojo |
| `capturas/04-telefono-detalle-compromiso.png` | Detalle con Tomar foto, Galería y Avance |
| `capturas/05-telefono-foto-por-subir.png` | Vista previa de la foto con descripción |
| `capturas/06-telefono-evidencia-adjuntada.png` | «Evidencia adjuntada.» con la foto subida |
| `capturas/07-telefono-marcado-realizado.png` | Compromiso movido a «Realizado» tras confirmar |
| `capturas/08-tablet-inicio-coordinadora.png` | Inicio de la coordinadora en tablet con «Por validar», «Resultado del equipo» y la tasa de resolución |
| `capturas/09-tablet-por-aprobar.png` | Bandeja «Validación» en tablet con la insignia «Suma» |
| `capturas/10-tablet-revision-con-foto.png` | Lista y detalle lado a lado con la foto arriba de Aprobar / Rechazar y «Ver en la web» |
| `capturas/11-tablet-rechazo-con-motivo.png` | Rechazo con motivo |
| `capturas/12-tablet-aprobado.png` | Aprobado: «Validada por Elena Muñoz Tapia» y la bandeja actualizada |

Las capturas se tomaron con la misma app ejecutada en Chromium (tamaños de iPhone 390 × 844 y de iPad Air horizontal
1180 × 820) contra Django local con datos de demostración ficticios.
