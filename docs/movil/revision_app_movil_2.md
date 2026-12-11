# Segunda revisión de la app móvil · PR #8 y siguientes pasos (EV4)

| | |
|---|---|
| Para | Matías Zepeda (app móvil) |
| Revisó | Equipo de sistema y AWS |
| Fecha | 11-12-2026 |
| Qué se revisó | PR #8 (`ev4/app-movil-revision`): 14 commits, R-01 a R-15 de la [primera revisión](revision_app_movil.md) |
| Servidor nuevo | `ev4-4.1.0`, publicado en https://3.211.71.204, con los datos para S-1, S-2 y S-3 (PR #9) |
| Presentación | Lunes 14-12-2026, 8:51 (grupo 4) |

**Resultado: el PR #8 está aprobado.** Las 15 observaciones están resueltas tal como se pedían, cada una en su commit.
Quedan unos detalles para el lunes (sección 2) y, si alcanza el tiempo, mostrar en la app los tres datos nuevos que
ya entrega el servidor (sección 3).

---

## 1. Lo que se comprobó en el PR #8

| Prueba | Resultado |
|---|---|
| `npm ci` | Instala sin errores; `@expo/vector-icons`, `expo-font` y `expo-asset` con las versiones que pide Expo 58 |
| `npm test` | **115 de 115** |
| `bash movil/scripts/probar_contra_api.sh` (integración contra Django) | **17 de 17**, con el script tal como está |
| `npm run lint` | Sin errores ni advertencias |
| `npx expo export --platform android --platform ios` | Compila para los dos |
| `git grep "Serena#" movil/` | Sin resultados: ya no hay contraseñas en la app |
| Capturas | Rojo de la web, íconos Ionicons, ícono propio «SGR La Serena» (sin el logo municipal), foto antes de Aprobar / Rechazar, aviso de puntaje al rechazar, «Validación» y «Ver en la web» |

| Obs. | Estado |
|---|---|
| R-01 Pruebas de integración | ✅ `moduleNameMapper` con los módulos del teléfono |
| R-02 Contraseña fuera del repositorio | ✅ Al azar en cada ejecución, sin valor por defecto |
| R-03 Colores e ícono | ✅ Paleta de `static/css/sgr.css`, estados del TUBO, ícono propio |
| R-04 Demo con el APK | ✅ `versionCode` 2, versión 1.1.0, Expo Go como plan B (falta compilar y probar el APK: ver M-02) |
| R-05 Foto antes de decidir | ✅ Evidencias arriba, aviso «La actividad dejará de sumar puntaje.», confirmación sin foto |
| R-06 Confirmación al mover | ✅ Mismos textos que el TUBO de la web, también para «Vencido» |
| R-07 Mismas palabras | ✅ «Validación», «Por validar», «Corregido tras un rechazo». **La web ahora también dice «Aprobar»** (servidor `ev4-4.1.0`) |
| R-08 PR a `main` | ✅ PR #8 (reemplaza al #7) |
| R-09 Tasa de resolución | ✅ Con los umbrales de la web (80 / 48) |
| R-10 Tarjeta vencida | ✅ Fondo rojo claro y borde como el TUBO |
| R-11 Íconos | ✅ Ionicons |
| R-12 Enlaces a la web | ✅ «Ver en la web», PDF y «¿Olvidaste tu contraseña?» |
| R-13 Solo https | ✅ En la app instalada (`__DEV__` permite http en desarrollo) |
| R-14 ESLint en las pruebas | ✅ `npm run lint` sobre todo |
| R-15 Documentación y capturas | ✅ Con dos detalles del README (M-01) |

---

## 2. Para el lunes

### M-01 · Dos frases del `README.md` principal

- [ ] Hecho

En la fila «App móvil» de la tabla de estado:

- Dice «Probada en iPhone (Expo Go) y tablet Android (APK)», pero el APK nuevo (1.1.0) aún no se prueba y
  `docs/movil/pruebas_app_movil.md` dice que falta la lista de la sección 5. Déjalo así recién cuando hagas M-02;
  mientras tanto: «Abierta en iPhone (Expo Go) y tablet Android (APK 1.0.0); falta probar el APK 1.1.0».
- Dice «bandeja por aprobar»: con las palabras nuevas es «bandeja de validación».

### M-02 · Compilar el APK 1.1.0 y probarlo en el teléfono de la demo

- [ ] APK compilado (`npm run android:apk`) e instalado
- [ ] Lista de la sección 5 de `pruebas_app_movil.md` completada en el dispositivo
- [ ] Resultado anotado en la tabla «Dispositivos reales» (fecha, modelo, qué se probó) y enlace del APK nuevo en
      `movil/README.md`

### M-03 · Contraseña nueva de las cuentas de demostración

- [ ] Hecho

El equipo de sistema cambió la contraseña de las cuentas de demostración en AWS y la pantalla de acceso de la web ya
no la muestra. **La nueva se entrega por interno: nunca en el repositorio, en capturas ni en diapositivas.** Al
cambiarla se cerraron las sesiones de la app de esas cuentas: en el teléfono y la tablet hay que volver a iniciar
sesión. Las pruebas de integración no se ven afectadas (usan su propia contraseña al azar en una base local).

### M-04 · «Ver en la web» en la demo

- [ ] Hecho

El botón abre la ficha en el navegador del teléfono, que tiene su propia sesión. Si lo van a mostrar, dejen la
sesión de la web iniciada en ese navegador antes de entrar a la sala.

### M-05 · Unir los PR

- [ ] PR #8 unido
- [ ] PR #7 cerrado

- Al unir el #8, el PR #7 debería quedar marcado como unido solo (el #8 incluye sus commits). Si no, ciérrenlo con
  el comentario «Reemplazado por #8».
- El PR #9 (servidor) y el #8 se pueden unir en cualquier orden. Si GitHub avisa de un conflicto en `README.md` o en
  `docs/movil/notas_app_movil.md`, avisen al equipo de sistema.

---

## 3. Datos nuevos de la API (ya publicados en AWS) · S-1, S-2 y S-3

Los nombres de los campos ya están fijos (servidor `ev4-4.1.0`, documentados en `docs/movil/notas_app_movil.md`,
secciones 4.4 y 4.5). Sugerencia: una rama `ev4/app-movil-indicadores`, un commit por punto
(`S-1 Mi cumplimiento en el inicio`, …) y un PR revisado, igual que antes.

### S-1 · «Mi cumplimiento» en el inicio [Si alcanza]

- [ ] Hecho

`GET /resumen/` ahora trae:

```json
"cumplimiento": {
  "porcentaje": 72.5, "color": "ambar", "sin_metas": false, "bajo_minimo": true,
  "minimo": 80, "tope": 120, "esperado_al_dia": 78.3, "dia": 72, "dias": 92,
  "equipo": null
}
```

Para la delegada y la coordinación, que no tienen metas propias: `sin_metas: true`, `porcentaje: null`,
`color: "neutro"`, y en `equipo` el resultado de su equipo:

```json
"equipo": {"promedio": 65.1, "color": "ambar", "integrantes": 5, "bajo_minimo": 2, "delegacion": null}
```

Es de todas sus delegaciones, o de una sola con `GET /resumen/?delegacion=DEL06` (entonces `delegacion` trae
`{"codigo", "nombre"}`).

**En la app** (`src/pantallas/Inicio.js`): una tarjeta grande arriba de las cifras, con los textos del tablero de la
web.

| Quién | Título | Valor | Detalle |
|---|---|---|---|
| Funcionario | «Mi cumplimiento» | `72,5 %` | «Mínimo exigido 80 % · tope 120 %» y «Esperado al día: 78,3 % · día 72 de 92» |
| Delegado o coordinación | «Resultado del equipo» | `65,1 %` | «5 integrantes · 2 bajo el mínimo» y lo esperado al día |

Colores del semáforo: `verde` → `COLORES.verde`, `ambar` → `COLORES.ambar`, `rojo` → `COLORES.rojo`,
`neutro` → `COLORES.gris`.

**Pruebas.** Agregar `cumplimiento` a la respuesta de `/resumen/` en `pruebas-utiles/servidorFalso.js`, una prueba de
pantalla para cada caso (con metas, sin metas con equipo) y una aserción en la integración: `cumplimiento.minimo` es
un número.

### S-2 · Si el compromiso suma puntaje [Si alcanza]

- [ ] Hecho

Cada compromiso (lista y detalle) trae `"puntua": true` o `false`, igual que la columna «Puntaje» de la bandeja de
validación de la web.

**En la app.** En `TarjetaCompromiso.js` y en el detalle, una insignia con los textos y colores de la web:

| `puntua` | Insignia | Colores |
|---|---|---|
| `true` | «Suma» | verde |
| `false` | «No suma» | gris |

En la revisión, al lado de Aprobar / Rechazar, ayuda a entender el aviso «dejará de sumar puntaje».

### S-3 · Tocar la cifra «Sin foto» [Si alcanza]

- [ ] Hecho

`GET /compromisos/?evidencia=sin` devuelve los abiertos sin ninguna foto: el mismo conjunto que cuenta
`compromisos.sin_evidencia` del resumen. `evidencia=con` devuelve los que tienen al menos una.

**En la app.**

- En `Inicio.js`, la cifra «Sin foto» con `onPress={() => irA({ evidencia: 'sin' })}`.
- En `ListaCompromisos.js`, un chip «Sin foto» que alterne `evidencia: 'sin'`. `filtrosParaApi` ya pasa cualquier
  filtro a la API.
- Prueba: tocar la cifra abre la lista y la API recibe `evidencia=sin`.

---

## 4. Cómo queda el trabajo en equipo (para el informe)

1. Primera revisión del equipo de sistema (`revision_app_movil.md`): 15 observaciones y 3 pedidos al servidor.
2. Matías las resuelve en el PR #8, un commit por observación.
3. Segunda revisión (este archivo): PR #8 aprobado, con detalles para el lunes.
4. El equipo de sistema publica en AWS los datos que la app necesita (`ev4-4.1.0`, PR #9) y cambia el botón de la web
   a «Aprobar», para usar las mismas palabras que la app.
5. Matías muestra esos datos en la app (S-1 a S-3).
