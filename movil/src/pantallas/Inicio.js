/** Pantalla 2 · Inicio: nombre, rol, delegación y números del período (GET /resumen/). */
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { resumen } from '../api/cliente';
import { Aviso, Boton, Cargando, Seccion } from '../componentes/basicos';
import { apruebaEvidencias, useSesion } from '../sesion/Sesion';
import { useDisposicion } from '../util/disposicion';
import { COLORES, ESTADOS, colorEstado, fecha, primerNombre } from '../util/formato';
import { useCarga } from '../util/useCarga';

function Cifra({ titulo, valor, colores, onPress, testID, ancho }) {
  const [color, fondo] = colores || [COLORES.primario, COLORES.azulFondo];
  return (
    <Pressable
      testID={testID}
      onPress={onPress}
      disabled={!onPress}
      accessibilityRole={onPress ? 'button' : 'text'}
      accessibilityLabel={`${titulo}: ${valor}`}
      style={({ pressed }) => [estilos.cifra, { backgroundColor: fondo, width: ancho }, pressed && { opacity: 0.8 }]}
    >
      <Text style={[estilos.cifraValor, { color }]}>{valor}</Text>
      <Text style={[estilos.cifraTitulo, { color }]}>{titulo}</Text>
    </Pressable>
  );
}

export default function Inicio({ navigation }) {
  const { usuario } = useSesion();
  const { columnas, anchoContenido } = useDisposicion();
  const { datos, error, cargando, refrescando, refrescar, recargar } = useCarga(resumen);
  const aprueba = apruebaEvidencias(usuario);

  // ancho de cada cifra según las columnas (teléfono 2, tablet 3 o 4): se descuentan el margen de la
  // pantalla (2 × 16), el relleno y borde de la sección (2 × 15) y las separaciones entre cifras
  const separacion = 10;
  const anchoCifra = Math.floor((Math.min(anchoContenido, 900) - 32 - 30 - separacion * (columnas - 1)) / columnas);

  const irA = (filtros) => navigation.navigate('Compromisos', { screen: 'ListaCompromisos', params: { filtros } });

  if (cargando && !datos) return <Cargando texto="Cargando tu resumen…" />;

  const c = datos && datos.compromisos;
  return (
    <ScrollView
      contentContainerStyle={[estilos.contenido, { maxWidth: 900 }]}
      style={{ backgroundColor: COLORES.fondo }}
      refreshControl={<RefreshControl refreshing={refrescando} onRefresh={refrescar} />}
    >
      <View style={estilos.saludo}>
        <Text style={estilos.hola} testID="saludo">
          Hola, {primerNombre(usuario.nombre)}
        </Text>
        <Text style={estilos.rol}>
          {usuario.rol.nombre}
          {usuario.cargo ? ` · ${usuario.cargo}` : ''}
        </Text>
        <Text style={estilos.delegacion}>{usuario.delegaciones.map((d) => d.nombre).join(' · ') || 'Todas las delegaciones'}</Text>
      </View>

      {error ? <Aviso tipo="error" texto={error.message} accion="Reintentar" onAccion={recargar} testID="error-resumen" /> : null}

      {datos && datos.periodo ? (
        <Aviso
          tipo={datos.periodo.abierto ? 'info' : 'alerta'}
          testID="periodo"
          texto={`${datos.periodo.nombre} · ${fecha(datos.periodo.inicio)} al ${fecha(datos.periodo.termino)}${
            datos.periodo.abierto ? '' : ' · período cerrado (solo lectura)'
          }`}
        />
      ) : null}

      {aprueba && datos ? (
        <Pressable
          testID="tarjeta-por-aprobar"
          accessibilityRole="button"
          onPress={() => navigation.navigate('PorAprobar')}
          style={({ pressed }) => [estilos.porAprobar, pressed && { opacity: 0.85 }]}
        >
          <Text style={estilos.porAprobarValor}>{datos.por_aprobar ?? 0}</Text>
          <View style={{ flex: 1 }}>
            <Text style={estilos.porAprobarTitulo}>Por aprobar</Text>
            <Text style={estilos.porAprobarDetalle}>Compromisos con foto que esperan tu revisión</Text>
          </View>
          <Text style={estilos.porAprobarFlecha}>›</Text>
        </Pressable>
      ) : null}

      {c ? (
        <>
          <Seccion titulo={aprueba ? 'Compromisos del equipo' : 'Mis compromisos'}>
            <View style={estilos.rejilla}>
              <Cifra testID="cifra-total" titulo="Total" valor={c.total} onPress={() => irA({})} ancho={anchoCifra} />
              <Cifra
                testID="cifra-vencidas"
                titulo="Vencidos"
                valor={c.vencidas}
                colores={[COLORES.rojo, COLORES.rojoFondo]}
                onPress={() => irA({ plazo: 'vencidas' })}
                ancho={anchoCifra}
              />
              <Cifra
                testID="cifra-sin-evidencia"
                titulo="Sin foto"
                valor={c.sin_evidencia}
                colores={[COLORES.ambar, COLORES.ambarFondo]}
                ancho={anchoCifra}
              />
              <Cifra
                testID="cifra-rechazadas"
                titulo="Rechazados"
                valor={c.rechazadas}
                colores={[COLORES.rojo, COLORES.rojoFondo]}
                onPress={() => irA({ validacion: 'RECHAZADA' })}
                ancho={anchoCifra}
              />
            </View>
          </Seccion>
          <Seccion titulo="Por estado">
            {ESTADOS.map((e) => {
              const n = (c.por_estado && c.por_estado[e.codigo]) || 0;
              const [color, fondo] = colorEstado(e.codigo);
              const pct = c.total ? Math.round((n * 100) / c.total) : 0;
              return (
                <Pressable
                  key={e.codigo}
                  testID={`estado-${e.codigo}`}
                  onPress={() => irA({ estado: e.codigo })}
                  accessibilityRole="button"
                  accessibilityLabel={`${e.nombre}: ${n}`}
                  style={estilos.filaEstado}
                >
                  <Text style={estilos.estadoNombre}>{e.nombre}</Text>
                  <View style={[estilos.barra, { backgroundColor: fondo }]}>
                    <View style={[estilos.barraLlena, { width: `${pct}%`, backgroundColor: color }]} />
                  </View>
                  <Text style={[estilos.estadoValor, { color }]}>{n}</Text>
                </Pressable>
              );
            })}
          </Seccion>
          {!aprueba ? (
            <Boton titulo="Ver mis compromisos" onPress={() => irA({})} testID="boton-mis-compromisos" />
          ) : null}
        </>
      ) : null}
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  contenido: { padding: 16, gap: 6, width: '100%', alignSelf: 'center' },
  saludo: { marginBottom: 6 },
  hola: { fontSize: 24, fontWeight: '700', color: COLORES.texto },
  rol: { fontSize: 15, color: COLORES.texto },
  delegacion: { fontSize: 14, color: COLORES.suave },
  rejilla: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  cifra: { borderRadius: 12, padding: 14, minHeight: 84, justifyContent: 'center' },
  cifraValor: { fontSize: 30, fontWeight: '800' },
  cifraTitulo: { fontSize: 14, fontWeight: '600' },
  porAprobar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    backgroundColor: COLORES.primario,
    borderRadius: 14,
    padding: 16,
    marginBottom: 12,
  },
  porAprobarValor: { fontSize: 36, fontWeight: '800', color: '#fff' },
  porAprobarTitulo: { fontSize: 18, fontWeight: '700', color: '#fff' },
  porAprobarDetalle: { fontSize: 13, color: '#dbe8f5' },
  porAprobarFlecha: { fontSize: 34, color: '#fff' },
  filaEstado: { flexDirection: 'row', alignItems: 'center', gap: 10, minHeight: 36 },
  estadoNombre: { width: 92, fontSize: 14, color: COLORES.texto },
  barra: { flex: 1, height: 10, borderRadius: 5, overflow: 'hidden' },
  barraLlena: { height: 10, borderRadius: 5 },
  estadoValor: { width: 32, textAlign: 'right', fontWeight: '700', fontSize: 15 },
});
