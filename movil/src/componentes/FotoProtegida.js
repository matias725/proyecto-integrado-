/**
 * Muestra una evidencia del servidor. El archivo exige el token en la cabecera Authorization
 * (sin token responde 401), así que no basta con la URL.
 */
import { useState } from 'react';
import { ActivityIndicator, Image, Linking, Pressable, StyleSheet, Text, View } from 'react-native';

import { COLORES, fechaHora, tamano } from '../util/formato';
import { useFuenteProtegida } from './fuenteProtegida';

export default function FotoProtegida({ evidencia, onAmpliar, alto, urlWeb }) {
  const fuente = useFuenteProtegida(evidencia.es_imagen ? evidencia.url : null);
  const [fallo, setFallo] = useState(false);

  if (!evidencia.es_imagen) {
    return (
      <Pressable
        style={[estilos.marco, estilos.documento]}
        testID={`evidencia-${evidencia.id}`}
        accessibilityRole="link"
        accessibilityLabel={`Abrir ${evidencia.nombre} en la web`}
        disabled={!urlWeb}
        onPress={() => urlWeb && Linking.openURL(urlWeb)}
      >
        <Text style={estilos.documentoTexto}>Documento PDF · {evidencia.nombre}</Text>
        <Text style={estilos.pie}>
          {tamano(evidencia.tamano)} · {evidencia.subida_por}
          {urlWeb ? ' · tocar para abrirlo en la web' : ''}
        </Text>
      </Pressable>
    );
  }
  return (
    <View style={estilos.contenedor} testID={`evidencia-${evidencia.id}`}>
      <Pressable
        accessibilityRole="imagebutton"
        accessibilityLabel={`Ver foto ${evidencia.descripcion || evidencia.nombre} en grande`}
        onPress={onAmpliar ? () => onAmpliar(evidencia) : undefined}
        style={[estilos.marco, alto ? { height: alto } : { aspectRatio: 4 / 3 }]}
      >
        {fuente && !fallo ? (
          <Image
            testID={`foto-${evidencia.id}`}
            source={fuente}
            style={StyleSheet.absoluteFill}
            resizeMode="cover"
            onError={() => setFallo(true)}
            accessibilityIgnoresInvertColors
          />
        ) : fallo ? (
          <Text style={estilos.pie}>No se pudo cargar la foto.</Text>
        ) : (
          <ActivityIndicator color={COLORES.primario} />
        )}
      </Pressable>
      <Text style={estilos.pie} numberOfLines={2}>
        {evidencia.descripcion ? `${evidencia.descripcion} · ` : ''}
        {evidencia.subida_por} · {fechaHora(evidencia.subida_en)}
      </Text>
    </View>
  );
}

/** Foto a pantalla completa (al tocar una evidencia). */
export function FotoAmpliada({ evidencia, onCerrar }) {
  const fuente = useFuenteProtegida(evidencia ? evidencia.url : null);
  if (!evidencia) return null;
  return (
    <Pressable style={estilos.ampliada} onPress={onCerrar} accessibilityLabel="Cerrar foto" testID="foto-ampliada">
      {fuente ? (
        <Image
          source={fuente}
          style={{ width: '100%', height: '85%' }}
          resizeMode="contain"
        />
      ) : null}
      <Text style={{ color: '#fff', marginTop: 12 }}>{evidencia.descripcion || evidencia.nombre} · toca para cerrar</Text>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  contenedor: { gap: 4 },
  marco: {
    width: '100%',
    borderRadius: 10,
    overflow: 'hidden',
    backgroundColor: COLORES.grisFondo,
    alignItems: 'center',
    justifyContent: 'center',
  },
  documento: { padding: 16, aspectRatio: undefined },
  documentoTexto: { color: COLORES.primario, fontWeight: '600' },
  pie: { fontSize: 12, color: COLORES.suave },
  ampliada: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(0,0,0,0.92)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 12,
  },
});
