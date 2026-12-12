/** Tarjeta de un compromiso en las listas: lo mismo que una tarjeta del TUBO de la web. */
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { COLORES, colorEstado, colorPlazo, colorValidacion, fecha, insigniaPuntaje, plural } from '../util/formato';
import { Insignia } from './basicos';

export default function TarjetaCompromiso({ compromiso: c, onPress, seleccionada = false, mostrarResponsable = false }) {
  const vencida = c.vencida && c.estado !== 'REALIZADO';
  const puntaje = insigniaPuntaje(c.puntua);
  return (
    <Pressable
      testID={`compromiso-${c.id}`}
      accessibilityRole="button"
      accessibilityLabel={`${c.folio}, ${c.titulo}, ${c.estado_nombre}${vencida ? ', vencido' : ''}`}
      onPress={() => onPress(c)}
      style={({ pressed }) => [
        estilos.tarjeta,
        vencida && estilos.vencida,
        seleccionada && estilos.seleccionada,
        pressed && { opacity: 0.85 },
      ]}
    >
      <View style={estilos.fila}>
        <Text style={estilos.folio}>{c.folio}</Text>
        <Insignia texto={c.estado_nombre} colores={colorEstado(c.estado)} />
      </View>
      <Text style={estilos.titulo} numberOfLines={2}>
        {c.titulo}
      </Text>
      {mostrarResponsable && c.responsable ? (
        <Text style={estilos.suave} numberOfLines={1}>
          {c.responsable.nombre} · {c.delegacion ? c.delegacion.nombre : ''}
        </Text>
      ) : null}
      {c.lugar ? (
        <Text style={estilos.suave} numberOfLines={1}>
          {c.lugar}
        </Text>
      ) : null}
      <View style={[estilos.fila, { flexWrap: 'wrap', gap: 6 }]}>
        <Text style={estilos.suave}>Compromiso: {fecha(c.fecha_compromiso)}</Text>
        <View style={estilos.insignias}>
          {c.plazo && c.estado !== 'REALIZADO' ? <Insignia texto={c.plazo.texto} colores={colorPlazo(c.plazo.clase)} /> : null}
          <Insignia
            testID={`fotos-${c.id}`}
            texto={c.total_evidencias ? plural(c.total_evidencias, 'foto', 'fotos') : 'Sin foto'}
            colores={c.total_evidencias ? [COLORES.azul, COLORES.azulFondo] : [COLORES.gris, COLORES.grisFondo]}
          />
          {c.validacion ? (
            <Insignia texto={c.corregida ? 'Corregido tras un rechazo' : c.validacion_nombre} colores={colorValidacion(c.validacion)} />
          ) : null}
          {puntaje ? <Insignia testID={`puntaje-${c.id}`} texto={puntaje.texto} colores={puntaje.colores} /> : null}
        </View>
      </View>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  tarjeta: {
    backgroundColor: COLORES.tarjeta,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORES.borde,
    padding: 14,
    gap: 6,
  },
  // como la tarjeta vencida del TUBO de la web: borde izquierdo rojo de 5 px y fondo rojo claro
  vencida: { borderLeftWidth: 5, borderLeftColor: COLORES.rojo, borderColor: COLORES.rojoBorde, backgroundColor: COLORES.rojoFondo },
  seleccionada: { borderColor: COLORES.primario, borderWidth: 2, backgroundColor: COLORES.primarioSuave },
  fila: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  insignias: { flexDirection: 'row', gap: 6, flexWrap: 'wrap', flexShrink: 1 },
  folio: { fontSize: 12, fontWeight: '700', color: COLORES.suave, letterSpacing: 0.3 },
  titulo: { fontSize: 16, fontWeight: '600', color: COLORES.texto },
  suave: { fontSize: 13, color: COLORES.suave },
});
