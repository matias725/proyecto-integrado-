/**
 * Pantalla 3 · Mis compromisos (GET /compromisos/) y pantalla 5 · Validación (GET /aprobaciones/).
 *
 * - Teléfono: lista a pantalla completa; al tocar una tarjeta se abre el detalle.
 * - Tablet (≥ 768 px de ancho): lista a la izquierda y detalle a la derecha, sin cambiar de pantalla.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { aprobaciones, compromisos } from '../api/cliente';
import { Aviso, Cargando, Vacio } from '../componentes/basicos';
import TarjetaCompromiso from '../componentes/TarjetaCompromiso';
import { apruebaEvidencias, useSesion } from '../sesion/Sesion';
import { avisarCambio, escucharCambios } from '../util/cambios';
import { useDisposicion } from '../util/disposicion';
import { COLORES, ESTADOS } from '../util/formato';
import DetalleCompromiso from './DetalleCompromiso';

const POR_PAGINA = 20;

function Chip({ texto, activo, onPress, testID }) {
  return (
    <Pressable
      testID={testID}
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: activo }}
      style={[estilos.chip, activo && estilos.chipActivo]}
    >
      <Text style={[estilos.chipTexto, activo && estilos.chipTextoActivo]}>{texto}</Text>
    </Pressable>
  );
}

/** Filtros visibles como chips. Se envían tal cual a la API (sección 4.5 del instructivo). */
export function filtrosParaApi(modo, filtros, q) {
  const base = { ...filtros, q: q.trim() || undefined, por_pagina: POR_PAGINA };
  if (modo === 'aprobaciones') {
    return { todas: base.todas, delegacion: base.delegacion, por_pagina: POR_PAGINA };
  }
  return base;
}

export default function ListaCompromisos({ navigation, route, modo = 'compromisos' }) {
  const { usuario, revisarError } = useSesion();
  const { tablet } = useDisposicion();
  const aprueba = apruebaEvidencias(usuario);
  const esBandeja = modo === 'aprobaciones';

  const [filtros, setFiltros] = useState((route && route.params && route.params.filtros) || {});
  const [busqueda, setBusqueda] = useState('');
  const [q, setQ] = useState('');
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [paginas, setPaginas] = useState(1);
  const [estado, setEstado] = useState('cargando'); // cargando | listo | refrescando | mas
  const [error, setError] = useState(null);
  const [seleccionado, setSeleccionado] = useState(null);
  const vigente = useRef(0);
  const sucio = useRef(false);

  // filtros que llegan desde las cifras de la pantalla de inicio
  // (se ajusta el estado durante el render cuando cambian los parámetros, sin un efecto extra)
  const filtrosRuta = route && route.params && route.params.filtros;
  const [rutaAnterior, setRutaAnterior] = useState(filtrosRuta);
  if (filtrosRuta !== rutaAnterior) {
    setRutaAnterior(filtrosRuta);
    if (filtrosRuta) {
      setFiltros(filtrosRuta);
      setBusqueda('');
      setQ('');
    }
  }

  // búsqueda con una pequeña espera para no llamar a la API en cada letra
  useEffect(() => {
    const t = setTimeout(() => setQ(busqueda), 400);
    return () => clearTimeout(t);
  }, [busqueda]);

  const cargar = useCallback(
    async (numeroPagina = 1, como = 'cargando') => {
      const n = ++vigente.current;
      setEstado(como);
      setError(null);
      const parametros = { ...filtrosParaApi(modo, filtros, q), pagina: numeroPagina };
      try {
        const r = esBandeja ? await aprobaciones(parametros) : await compromisos(parametros);
        if (n !== vigente.current) return;
        setItems((antes) => (numeroPagina === 1 ? r.resultados : [...antes, ...r.resultados.filter((x) => !antes.some((a) => a.id === x.id))]));
        setTotal(r.total);
        setPagina(r.pagina);
        setPaginas(r.paginas);
      } catch (e) {
        if (n !== vigente.current) return;
        if (!(await revisarError(e))) setError(e);
      } finally {
        if (n === vigente.current) setEstado('listo');
      }
    },
    [modo, filtros, q, esBandeja, revisarError],
  );

  useEffect(() => {
    // cargar datos del servidor al montar o al cambiar filtros es justo el uso previsto de un efecto
    // eslint-disable-next-line react-hooks/set-state-in-effect
    cargar(1);
  }, [cargar]);

  // si otra pantalla cambió un compromiso, recargar al volver a esta
  useEffect(() => escucharCambios(() => (sucio.current = true)), []);
  useEffect(() => {
    if (!navigation || !navigation.addListener) return undefined;
    return navigation.addListener('focus', () => {
      if (sucio.current) {
        sucio.current = false;
        cargar(1, 'refrescando');
      }
    });
  }, [navigation, cargar]);

  const alternar = (clave, valor) =>
    setFiltros((f) => {
      const nuevo = { ...f };
      if (nuevo[clave] === valor) delete nuevo[clave];
      else nuevo[clave] = valor;
      return nuevo;
    });

  const abrir = (c) => {
    if (tablet) setSeleccionado(c.id);
    else navigation.navigate('DetalleCompromiso', { id: c.id, folio: c.folio });
  };

  // en la tablet, el detalle avisa a la lista directamente
  const alCambiarDetalle = () => {
    avisarCambio();
    sucio.current = false;
    cargar(1, 'refrescando');
  };

  const masDelegaciones = usuario && usuario.delegaciones && usuario.delegaciones.length > 1;

  const cabecera = (
    <View style={estilos.cabecera}>
      {!esBandeja ? (
        <TextInput
          testID="campo-busqueda"
          style={estilos.busqueda}
          value={busqueda}
          onChangeText={setBusqueda}
          placeholder="Buscar por título, lugar o folio"
          returnKeyType="search"
          autoCorrect={false}
          clearButtonMode="while-editing"
          accessibilityLabel="Buscar compromisos"
        />
      ) : null}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={estilos.chips}>
        {esBandeja ? (
          <>
            <Chip testID="filtro-con-foto" texto="Con foto" activo={!filtros.todas} onPress={() => alternar('todas', undefined)} />
            <Chip testID="filtro-todas" texto="Todas" activo={!!filtros.todas} onPress={() => alternar('todas', 1)} />
          </>
        ) : (
          <>
            <Chip testID="filtro-vencidas" texto="Vencidos" activo={filtros.plazo === 'vencidas'} onPress={() => alternar('plazo', 'vencidas')} />
            <Chip testID="filtro-semana" texto="Vencen esta semana" activo={filtros.plazo === 'semana'} onPress={() => alternar('plazo', 'semana')} />
            {aprueba ? <Chip testID="filtro-mios" texto="Solo míos" activo={!!filtros.mios} onPress={() => alternar('mios', 1)} /> : null}
            <Chip testID="filtro-sin-foto" texto="Sin foto" activo={filtros.evidencia === 'sin'} onPress={() => alternar('evidencia', 'sin')} />
            <Chip testID="filtro-rechazados" texto="Rechazados" activo={filtros.validacion === 'RECHAZADA'} onPress={() => alternar('validacion', 'RECHAZADA')} />
            {ESTADOS.map((e) => (
              <Chip key={e.codigo} testID={`filtro-${e.codigo}`} texto={e.nombre} activo={filtros.estado === e.codigo} onPress={() => alternar('estado', e.codigo)} />
            ))}
          </>
        )}
        {masDelegaciones
          ? usuario.delegaciones.map((d) => (
              <Chip key={d.codigo} testID={`filtro-${d.codigo}`} texto={d.nombre} activo={filtros.delegacion === d.codigo} onPress={() => alternar('delegacion', d.codigo)} />
            ))
          : null}
      </ScrollView>
      <Text style={estilos.contador} testID="contador">
        {estado === 'cargando' ? 'Buscando…' : `${total} ${total === 1 ? 'compromiso' : 'compromisos'}`}
      </Text>
      {error ? <Aviso tipo="error" texto={error.message} accion="Reintentar" onAccion={() => cargar(1)} testID="error-lista" /> : null}
    </View>
  );

  const lista =
    estado === 'cargando' && !items.length ? (
      <View style={{ flex: 1 }}>
        {cabecera}
        <Cargando />
      </View>
    ) : (
      <FlatList
        testID="lista"
        data={items}
        keyExtractor={(c) => String(c.id)}
        renderItem={({ item }) => (
          <TarjetaCompromiso compromiso={item} onPress={abrir} seleccionada={tablet && item.id === seleccionado} mostrarResponsable={aprueba} />
        )}
        ListHeaderComponent={cabecera}
        ListEmptyComponent={
          error ? null : esBandeja ? (
            <Vacio titulo="No hay compromisos por validar" detalle="Cuando un funcionario suba una foto de evidencia aparecerá aquí." />
          ) : (
            <Vacio titulo="No hay compromisos con estos filtros" detalle="Prueba quitando un filtro o cambiando la búsqueda." />
          )
        }
        ListFooterComponent={estado === 'mas' ? <ActivityIndicator style={{ margin: 16 }} color={COLORES.primario} /> : null}
        contentContainerStyle={estilos.listaContenido}
        ItemSeparatorComponent={() => <View style={{ height: 10 }} />}
        onEndReached={() => {
          if (estado === 'listo' && pagina < paginas) cargar(pagina + 1, 'mas');
        }}
        onEndReachedThreshold={0.4}
        refreshControl={<RefreshControl refreshing={estado === 'refrescando'} onRefresh={() => cargar(1, 'refrescando')} />}
        keyboardShouldPersistTaps="handled"
      />
    );

  if (!tablet) return <View style={estilos.fondo}>{lista}</View>;

  return (
    <View style={[estilos.fondo, estilos.dividida]} testID="vista-dividida">
      <View style={estilos.columnaLista}>{lista}</View>
      <View style={estilos.columnaDetalle}>
        {seleccionado ? (
          <DetalleCompromiso key={seleccionado} id={seleccionado} onCambio={alCambiarDetalle} incrustado />
        ) : (
          <Vacio titulo="Elige un compromiso" detalle="Su detalle, fotos y acciones aparecerán aquí." />
        )}
      </View>
    </View>
  );
}

const estilos = StyleSheet.create({
  fondo: { flex: 1, backgroundColor: COLORES.fondo },
  dividida: { flexDirection: 'row' },
  columnaLista: { width: 400, maxWidth: '45%', borderRightWidth: 1, borderRightColor: COLORES.borde },
  columnaDetalle: { flex: 1 },
  cabecera: { gap: 8, marginBottom: 10 },
  busqueda: {
    borderWidth: 1,
    borderColor: COLORES.borde,
    borderRadius: 10,
    paddingHorizontal: 12,
    minHeight: 44,
    fontSize: 15,
    backgroundColor: '#fff',
    color: COLORES.texto,
  },
  chips: { gap: 8, paddingVertical: 2 },
  chip: {
    borderWidth: 1,
    borderColor: COLORES.borde,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 7,
    backgroundColor: '#fff',
  },
  chipActivo: { backgroundColor: COLORES.primario, borderColor: COLORES.primario },
  chipTexto: { fontSize: 14, color: COLORES.texto },
  chipTextoActivo: { color: '#fff', fontWeight: '600' },
  contador: { fontSize: 13, color: COLORES.suave },
  listaContenido: { padding: 16, flexGrow: 1 },
});
