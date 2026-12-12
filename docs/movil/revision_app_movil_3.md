# Tercera revisión de la app móvil · PR #10 y cierre para la presentación (EV4)

| | |
|---|---|
| Para | Matías Zepeda (app móvil) |
| Revisó | Equipo de sistema y AWS |
| Fecha | 11-12-2026 |
| Qué se revisó | PR #10 (`ev4/app-movil-indicadores`): M-01 y S-1 a S-3 de la [segunda revisión](revision_app_movil_2.md) |
| Servidor | `ev4-4.1.0` publicado en https://3.211.71.204 (PR #9) |
| Presentación | Lunes 14-12-2026, 8:51 (grupo 4) |

> **Seguimiento (12-12-2026):** Matías resolvió A-01 y A-02 en el PR #10 (`1dc233f` y `def58bd`). El PR #10 queda
> **aprobado sin pendientes de código**; siguen el orden para unir (sección 3) y los dispositivos (sección 4).

**Resultado: el PR #10 está aprobado con un ajuste.** Hay que arreglar la insignia «Suma», que en el teléfono queda
cortada (A-01). Lo demás funciona con el servidor publicado. Antes del lunes quedan: el orden para unir los PR
(sección 3), el APK final y el ensayo en los dispositivos (sección 4).

---

## 1. Lo que se comprobó en el PR #10

| Prueba | Resultado |
|---|---|
| `npm test` | **128 de 128** (13 nuevas) |
| `npm run lint` | Sin errores ni advertencias |
| Integración (`bash movil/scripts/probar_contra_api.sh`) con el PR #9 unido en local | **17 de 17**, con las aserciones nuevas de `cumplimiento`, `puntua` y `evidencia=sin` |
| Unión del PR #10 con el PR #9 | Sin conflictos |
| `npx expo export --platform android --platform ios` | Compila para los dos |
| Contraseñas en `movil/` | Ninguna |
| Capturas 02, 03 y 08 | Ver A-01 (insignia cortada en la 03) |

En las capturas:

- «Mi cumplimiento» usa coma decimal, como la web, con las líneas «Mínimo exigido 80 % · tope 150 %» y
  «Esperado al día: …», y el aviso «Bajo el mínimo exigido».
- La coordinadora ve «Resultado del equipo», con integrantes y cuántos están bajo el mínimo.
- Hay chip «Sin foto» en la lista e insignia «Suma» en las tarjetas.

| Punto | Commit | Estado |
|---|---|---|
| M-01 README | `f66ac8d` | ✅ «bandeja de validación» y «Abierta en iPhone (Expo Go) y tablet Android (APK 1.0.0); falta probar el APK 1.1.0» |
| S-1 Mi cumplimiento | `5a70fb4` | ✅ Con el semáforo y los textos del tablero de la web; «Resultado del equipo» para quien no tiene metas; no se muestra si el servidor no lo entrega |
| S-2 Suma / No suma | `b6d668f` | ✅ En tarjetas, detalle y revisión (ver A-01 para el teléfono) |
| S-3 Sin foto | `c5fbc4a` | ✅ La cifra abre la lista con `evidencia=sin`, y hay un chip «Sin foto» |
| Documentación | `8328548` | ✅ APP-32 a APP-34, conteos y capturas contra el servidor 4.1.0 |

---

## 2. Ajustes al código

### A-01 · La insignia «Suma» queda cortada en el teléfono [Lunes]

- [x] Hecho · commit `1dc233f` (revisado: la cuarta insignia baja a una segunda línea dentro de la tarjeta)

**Qué pasa.** En `docs/movil/capturas/03-telefono-mis-compromisos.png`, la cuarta insignia de las tarjetas («Suma»)
se sale por el borde derecho. Con cuatro insignias (plazo, fotos, validación y puntaje), la fila no pasa a la línea
siguiente. El contenedor de las insignias no se achica, porque en React Native las vistas tienen `flexShrink: 0` por
defecto, y entonces su `flexWrap` nunca llega a actuar.

**Cambio** en `movil/src/componentes/TarjetaCompromiso.js` (línea 72):

```js
insignias: { flexDirection: 'row', gap: 6, flexWrap: 'wrap', flexShrink: 1 },
```

**Cómo comprobarlo.** Volver a tomar la captura 03 (teléfono de 390 px): las insignias que no caben bajan a una
segunda línea dentro de la tarjeta. Revisar también una tarjeta con «Corregido tras un rechazo», que es la insignia
más larga.

### A-02 · Detalles menores [Si alcanza]

- [x] Hecho · commit `def58bd` (revisado: 128 de 128 pruebas y `npm run lint` sin errores)

- `src/pantallas/DetalleCompromiso.js` (líneas 149 a 150 y 227 a 230) calcula `insigniaPuntaje(c.puntua)` seis
  veces. Mejor guardarlo una vez, como ya se hace en la tarjeta: `const puntaje = insigniaPuntaje(c.puntua);`.
- `__tests__/sesion.test.js` (líneas 185 y 193): el servidor falso responde `sistema: 'ev4-4.0.0'`; ahora es
  `ev4-4.1.0`. Es solo un dato de prueba, pero así queda igual al servidor real.
- `README.md`, fila «App móvil» de la tabla de estado: se puede agregar que muestra «Mi cumplimiento», el puntaje y
  el filtro «Sin foto».

---

## 3. Orden para unir los PR [Lunes]

- [ ] 1. Unir el **PR #9** (servidor). Las pruebas de integración del #10 necesitan sus datos.
- [ ] 2. Unir el **PR #8** y tocar **«Delete branch»** (borrar `ev4/app-movil-revision`).
- [ ] 3. Revisar que el **PR #10** ahora diga `base: main` y unirlo.
- [ ] 4. Revisar que el PR #7 quedó marcado como unido; si no, cerrarlo con «Reemplazado por #8».

> **Ojo con el paso 2.** El PR #10 apunta a la rama del PR #8, no a `main`. GitHub cambia su base a `main` solo si se
> borra esa rama al unir el #8. Si no se borra, el #10 se uniría a la rama del #8 y la app con S-1 a S-3 nunca
> llegaría a `main`. Si GitHub no lo cambia solo, se cambia a mano: en el PR #10, «Edit», junto al título → base
> `main`.

Después de unir los tres, el equipo de sistema vuelve a publicar en AWS desde `main`. Es el mismo código del
servidor que ya está publicado, pero así AWS queda en la rama principal.

---

## 4. En los dispositivos, antes de entrar a la sala [Lunes]

### M-02 · APK con el código final

- [ ] Hecho

- Compilar el APK **después de unir el PR #10**, para que incluya «Mi cumplimiento», el puntaje y «Sin foto».
- Si ya hay instalado un APK con `versionCode` 2, subirlo a **3** y la versión a **1.2.0** en `movil/app.json`, para
  que el teléfono lo instale como actualización.
- Completar en el teléfono de la demo la lista de la sección 5 de `docs/movil/pruebas_app_movil.md`. Anotar el
  resultado en la tabla «Dispositivos reales» y el enlace del APK nuevo en `movil/README.md`.
- Al terminar, actualizar la fila «App móvil» del `README.md`: «Probada en …» en vez de «falta probar el APK».

### M-03 · Contraseña nueva

- [ ] Hecho

Las cuentas de demostración tienen la contraseña nueva que entregó el equipo por interno. Al cambiarla se cerraron
las sesiones de la app: volver a iniciar sesión en el teléfono y en la tablet.

### M-04 · Sesión de la web en el teléfono

- [ ] Hecho

«Ver en la web» abre el navegador del teléfono, que tiene su propia sesión. Si lo van a mostrar, dejen la sesión de
la web iniciada ahí antes de la presentación.

### Ensayo del recorrido de la demo

- [ ] Hecho

Con el laboratorio de AWS encendido al menos 10 minutos antes:

1. `bcastillo` en el teléfono (APK): ver «Mi cumplimiento», abrir un compromiso, tomar una foto con sentido,
   subirla y marcar realizado (confirmando).
2. `emunoz` en la tablet o en la web: «Validación» → ver la foto → **Aprobar** (o rechazar con motivo y mostrar que
   resta puntaje).
3. Mostrar «Validada por Elena Muñoz Tapia» y que el compromiso dejó de estar «Por validar».
4. Plan B si falla el teléfono: Expo Go en el iPhone con el computador encendido, o la web desde el navegador.

---

## 5. Cambio del servidor hecho durante esta revisión

Al revisar el flujo de la demo con la contraseña nueva apareció un problema en la **pantalla de acceso de la web**:

- **Qué pasaba.** Al tocar una cuenta de evaluación (`bcastillo`, `emunoz`…), el script de la página completaba la
  contraseña antigua, que estaba fija en el código. Con la contraseña nueva, el inicio de sesión fallaba, y con 5
  intentos fallidos la cuenta queda bloqueada unos minutos, justo lo que no puede pasar en la demo.
- **Arreglo.** El botón completa solo el usuario. La contraseña solo se completa si la pantalla la muestra
  (`SGR_CLAVE_DEMO_VISIBLE`); en AWS está oculta, así que la escribe la persona.
- **Dónde.** Commit `f547e34` en el PR #9. Se reforzaron las pruebas AC-05 y UI-01.
- **Estado.** Publicado en AWS el 11-12-2026: la página y su script ya no traen ninguna contraseña.

---

## 6. Cómo queda el trabajo en equipo (para el informe)

| Paso | Quién | Qué |
|---|---|---|
| 1 | Equipo de sistema | [Primera revisión](revision_app_movil.md): R-01 a R-15 y pedidos al servidor S-1 a S-3 |
| 2 | Matías | PR #8: R-01 a R-15, un commit por observación |
| 3 | Equipo de sistema | [Segunda revisión](revision_app_movil_2.md): PR #8 aprobado; servidor `ev4-4.1.0` con los datos de S-1 a S-3 y el botón «Aprobar» en la web (PR #9) |
| 4 | Matías | PR #10: M-01 y S-1 a S-3 en la app |
| 5 | Equipo de sistema | Tercera revisión (este archivo): PR #10 aprobado con A-01; arreglo de la pantalla de acceso |
| 6 | Matías | Revisa y aprueba el PR #9 en GitHub; corrige A-01; une los PR en el orden de la sección 3 |
