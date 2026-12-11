/** Pantalla 2 · Inicio: nombre, rol, delegación y números del período (GET /resumen/). */
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { resumen } from '../api/cliente';
import { Aviso, Boton, Cargando, Seccion } from '../componentes/basicos';
import { apruebaEvidencias, useSesion } from '../sesion/Sesion';
import { useDisposicion } from '../util/disposicion';
import { COLORES, ESTADOS, colorEstado, colorSemaforo, fecha, plural, porcentaje, primerNombre } from '../util/formato';
import { useCarga } from '../util/useCarga';

function Cifra({ titulo, valor, colores, onPress, testID, ancho }) {
  const [color, fondo] = colores || [COLORES.azul, COLORES.azulFondo];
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

/** Tasa de resolución como el TUBO de la web: realizados / total; verde desde 80 % (meta habitual), ámbar desde 48 %. */
export function tasaResolucion(c) {
  if (!c) return null;
  const realizados = (c.por_estado && c.por_estado.REALIZADO) || 0;
  const porcentaje = c.total ? Math.round((realizados * 100) / c.total) : 0;
  const colores =
    porcentaje >= 80
      ? [COLORES.verde, COLORES.verdeFondo]
      : porcentaje >= 48
        ? [COLORES.ambar, COLORES.ambarFondo]
        : [COLORES.rojo, COLORES.rojoFondo];
  return { realizados, porcentaje, colores };
}

/**
 * «Mi cumplimiento» o «Resultado del equipo», con los textos del tablero de la web (GET /resumen/ → cumplimiento,
 * servidor ev4-4.1.0). Devuelve null si el servidor no lo entrega o si no hay nada que mostrar.
 */
export function tarjetaCumplimiento(cu) {
  if (!cu) return null;
  const esperado =
    cu.esperado_al_dia !== null && cu.esperado_al_dia !== undefined
      ? `Esperado al día: ${porcentaje(cu.esperado_al_dia)} · día ${cu.dia} de ${cu.dias}`
      : null;
  if (!cu.sin_metas) {
    return {
      titulo: 'Mi cumplimiento',
      valor: porcentaje(cu.porcentaje),
      colores: colorSemaforo(cu.color),
      detalle: [`Mínimo exigido ${porcentaje(cu.minimo)} · tope ${porcentaje(cu.tope)}`, esperado].filter(Boolean),
      bajoMinimo: !!cu.bajo_minimo,
    };
  }
  const e = cu.equipo;
  if (!e) return null;
  return {
    titulo: e.delegacion ? `Resultado del equipo · ${e.delegacion.nombre}` : 'Resultado del equipo',
    valor: porcentaje(e.promedio),
    colores: colorSemaforo(e.color),
    detalle: [`${plural(e.integrantes, 'integrante', 'integrantes')} · ${e.bajo_minimo} bajo el mínimo`, esperado].filter(Boolean),
    bajoMinimo: false,
  };
}

function Cumplimiento({ datos }) {
  const t = tarjetaCumplimiento(datos);
  if (!t) return null;
  const [color, fondo] = t.colores;
  return (
    <View
      testID="tarjeta-cumplimiento"
      accessible
      accessibilityLabel={`${t.titulo}: ${t.valor}`}
      style={[estilos.cumplimiento, { backgroundColor: fondo, borderColor: color }]}
    >
      <Text style={[estilos.cumplimientoTitulo, { color }]}>{t.titulo}</Text>
      <Text style={[estilos.cumplimientoValor, { color }]}>{t.valor}</Text>
      {t.detalle.map((linea) => (
        <Text key={linea} style={[estilos.cumplimientoDetalle, { color }]}>
          {linea}
        </Text>
      ))}
      {t.bajoMinimo ? <Text style={[estilos.cumplimientoAlerta, { color }]}>Bajo el mínimo exigido</Text> : null}
    </View>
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
  const tasa = tasaResolucion(c);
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
            <Text style={estilos.porAprobarTitulo}>Por validar</Text>
            <Text style={estilos.porAprobarDetalle}>Compromisos con foto que esperan tu revisión</Text>
          </View>
          <Text style={estilos.porAprobarFlecha}>›</Text>
        </Pressable>
      ) : null}

      {datos ? <Cumplimiento datos={datos.cumplimiento} /> : null}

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
                onPress={() => irA({ evidencia: 'sin' })}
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
            <Pressable
              testID="tasa-resolucion"
              accessibilityRole="button"
              accessibilityLabel={`Tasa de resolución: ${tasa.porcentaje} %`}
              onPress={() => irA({ estado: 'REALIZADO' })}
              style={[estilos.tasa, { backgroundColor: tasa.colores[1] }]}
            >
              <Text style={[estilos.cifraValor, { color: tasa.colores[0] }]}>{tasa.porcentaje} %</Text>
              <View style={{ flex: 1 }}>
                <Text style={[estilos.cifraTitulo, { color: tasa.colores[0] }]}>Tasa de resolución</Text>
                <Text style={[estilos.tasaDetalle, { color: tasa.colores[0] }]}>
                  Realizados {tasa.realizados} de {c.total} · meta habitual 80 %
                </Text>
              </View>
            </Pressable>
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
  cumplimiento: { borderRadius: 14, borderLeftWidth: 5, padding: 16, marginBottom: 12, gap: 2 },
  cumplimientoTitulo: { fontSize: 15, fontWeight: '700' },
  cumplimientoValor: { fontSize: 40, fontWeight: '800' },
  cumplimientoDetalle: { fontSize: 14 },
  cumplimientoAlerta: { fontSize: 13, fontWeight: '700', marginTop: 4 },
  tasa: { flexDirection: 'row', alignItems: 'center', gap: 14, borderRadius: 12, padding: 14 },
  tasaDetalle: { fontSize: 13 },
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
  porAprobarDetalle: { fontSize: 13, color: '#F3D6D6' },
  porAprobarFlecha: { fontSize: 34, color: '#fff' },
  filaEstado: { flexDirection: 'row', alignItems: 'center', gap: 10, minHeight: 36 },
  estadoNombre: { width: 92, fontSize: 14, color: COLORES.texto },
  barra: { flex: 1, height: 10, borderRadius: 5, overflow: 'hidden' },
  barraLlena: { height: 10, borderRadius: 5 },
  estadoValor: { width: 32, textAlign: 'right', fontWeight: '700', fontSize: 15 },
});
