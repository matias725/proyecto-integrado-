/** Piezas visuales reutilizadas por todas las pantallas. */
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { COLORES } from '../util/formato';

export function Boton({ titulo, onPress, variante = 'primario', cargando = false, deshabilitado = false, testID, pequeno, accessibilityLabel }) {
  const inactivo = deshabilitado || cargando;
  const v = VARIANTES[variante] || VARIANTES.primario;
  return (
    <Pressable
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel || titulo}
      accessibilityState={{ disabled: inactivo, busy: cargando }}
      disabled={inactivo}
      onPress={onPress}
      style={({ pressed }) => [
        estilos.boton,
        pequeno && estilos.botonPequeno,
        { backgroundColor: v.fondo, borderColor: v.borde },
        pressed && { opacity: 0.8 },
        inactivo && { opacity: 0.5 },
      ]}
    >
      {cargando ? (
        <ActivityIndicator color={v.texto} />
      ) : (
        <Text style={[estilos.botonTexto, pequeno && estilos.botonTextoPequeno, { color: v.texto }]}>{titulo}</Text>
      )}
    </Pressable>
  );
}

const VARIANTES = {
  primario: { fondo: COLORES.primario, borde: COLORES.primario, texto: '#fff' },
  secundario: { fondo: '#fff', borde: COLORES.primario, texto: COLORES.primario },
  exito: { fondo: COLORES.verde, borde: COLORES.verde, texto: '#fff' },
  peligro: { fondo: '#fff', borde: COLORES.rojo, texto: COLORES.rojo },
  peligroLleno: { fondo: COLORES.rojo, borde: COLORES.rojo, texto: '#fff' },
};

export function Insignia({ texto, colores, testID }) {
  const [color, fondo] = colores;
  return (
    <View testID={testID} style={[estilos.insignia, { backgroundColor: fondo }]}>
      <Text style={[estilos.insigniaTexto, { color }]}>{texto}</Text>
    </View>
  );
}

const TIPOS_AVISO = {
  error: [COLORES.rojo, COLORES.rojoFondo],
  exito: [COLORES.verde, COLORES.verdeFondo],
  info: [COLORES.primario, COLORES.azulFondo],
  alerta: [COLORES.ambar, COLORES.ambarFondo],
};

export function Aviso({ tipo = 'info', texto, testID, accion, onAccion }) {
  if (!texto) return null;
  const [color, fondo] = TIPOS_AVISO[tipo] || TIPOS_AVISO.info;
  return (
    <View
      testID={testID}
      accessibilityRole={tipo === 'error' ? 'alert' : undefined}
      accessibilityLiveRegion="polite"
      style={[estilos.aviso, { backgroundColor: fondo, borderLeftColor: color }]}
    >
      <Text style={[estilos.avisoTexto, { color }]}>{texto}</Text>
      {accion ? (
        <Pressable accessibilityRole="button" onPress={onAccion} hitSlop={8}>
          <Text style={[estilos.avisoAccion, { color }]}>{accion}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

export function Cargando({ texto = 'Cargando…' }) {
  return (
    <View style={estilos.centro} testID="cargando">
      <ActivityIndicator size="large" color={COLORES.primario} />
      <Text style={estilos.suave}>{texto}</Text>
    </View>
  );
}

export function Vacio({ titulo, detalle }) {
  return (
    <View style={estilos.centro}>
      <Text style={estilos.vacioTitulo}>{titulo}</Text>
      {detalle ? <Text style={[estilos.suave, { textAlign: 'center' }]}>{detalle}</Text> : null}
    </View>
  );
}

export function Seccion({ titulo, children, derecha }) {
  return (
    <View style={estilos.seccion}>
      <View style={estilos.seccionCabecera}>
        <Text style={estilos.seccionTitulo}>{titulo}</Text>
        {derecha}
      </View>
      {children}
    </View>
  );
}

export function Dato({ etiqueta, valor }) {
  if (valor === null || valor === undefined || valor === '') return null;
  return (
    <View style={estilos.dato}>
      <Text style={estilos.datoEtiqueta}>{etiqueta}</Text>
      <Text style={estilos.datoValor}>{valor}</Text>
    </View>
  );
}

export const estilos = StyleSheet.create({
  boton: {
    minHeight: 48,
    paddingHorizontal: 18,
    borderRadius: 10,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
  },
  botonPequeno: { minHeight: 36, paddingHorizontal: 12 },
  botonTexto: { fontSize: 16, fontWeight: '600' },
  botonTextoPequeno: { fontSize: 14 },
  insignia: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999, alignSelf: 'flex-start' },
  insigniaTexto: { fontSize: 12, fontWeight: '600' },
  aviso: { borderLeftWidth: 4, borderRadius: 8, padding: 12, marginVertical: 6, gap: 6 },
  avisoTexto: { fontSize: 14, lineHeight: 20 },
  avisoAccion: { fontSize: 14, fontWeight: '700', textDecorationLine: 'underline' },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24, gap: 10 },
  suave: { color: COLORES.suave, fontSize: 14 },
  vacioTitulo: { fontSize: 17, fontWeight: '600', color: COLORES.texto, textAlign: 'center' },
  seccion: {
    backgroundColor: COLORES.tarjeta,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORES.borde,
    padding: 14,
    marginBottom: 12,
    gap: 8,
  },
  seccionCabecera: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  seccionTitulo: { fontSize: 13, fontWeight: '700', color: COLORES.suave, textTransform: 'uppercase', letterSpacing: 0.5 },
  dato: { gap: 2, minWidth: 140, flexShrink: 1 },
  datoEtiqueta: { fontSize: 12, color: COLORES.suave },
  datoValor: { fontSize: 15, color: COLORES.texto },
});
