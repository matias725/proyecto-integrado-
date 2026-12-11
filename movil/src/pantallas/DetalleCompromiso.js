/**
 * Pantallas 4 y 5 · Detalle del compromiso: datos, fotos, historial y las acciones que el servidor permite
 * a la persona conectada (`permisos`): subir foto (cámara o galería), mover en el TUBO, aprobar o rechazar.
 *
 * Se usa como pantalla propia en el teléfono y como panel derecho en la tablet (allí se monta de nuevo
 * con `key` al elegir otro compromiso, así no queda nada a medio hacer del anterior).
 */
import { useCallback, useState } from 'react';
import { Image, Linking, Modal, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { aprobar, compromiso, moverEstado, rechazar, subirEvidencia } from '../api/cliente';
import { obtenerFoto } from '../api/fotos';
import { confirmar } from '../util/confirmar';
import { Aviso, Boton, Cargando, Dato, Insignia, Seccion } from '../componentes/basicos';
import FotoProtegida, { FotoAmpliada } from '../componentes/FotoProtegida';
import { useSesion } from '../sesion/Sesion';
import { COLORES, colorEstado, colorPlazo, colorValidacion, fecha, fechaHora, insigniaPuntaje, nombreEstado } from '../util/formato';
import { useCarga } from '../util/useCarga';

export default function DetalleCompromiso({ id, onCambio, incrustado = false }) {
  const { revisarError } = useSesion();
  const obtener = useCallback(() => compromiso(id), [id]);
  const { datos: c, setDatos, error, cargando, refrescando, refrescar, recargar } = useCarga(obtener);
  const [mensaje, setMensaje] = useState(null); // {tipo, texto}
  const [ocupado, setOcupado] = useState(null); // qué acción está en curso
  const [foto, setFoto] = useState(null); // foto elegida, aún sin subir
  const [descripcion, setDescripcion] = useState('');
  const [observacion, setObservacion] = useState('');
  const [rechazando, setRechazando] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [ampliada, setAmpliada] = useState(null);

  async function ejecutar(nombre, accion) {
    if (ocupado) return; // evita el doble toque mientras espera al servidor
    setOcupado(nombre);
    setMensaje(null);
    try {
      await accion();
    } catch (e) {
      if (await revisarError(e)) return;
      setMensaje({ tipo: 'error', texto: e.message });
      // el compromiso cambió en otro lado (otra persona, la web): se recarga para mostrar lo vigente
      if (['ya_decidido', 'mismo_estado', 'periodo_cerrado'].includes(e.codigo)) refrescar();
      if (e.codigo === 'no_encontrado' && onCambio) onCambio();
    } finally {
      setOcupado(null);
    }
  }

  const elegir = (origen) =>
    ejecutar(origen, async () => {
      const f = await obtenerFoto(origen);
      if (f) setFoto(f);
    });

  const subir = () =>
    ejecutar('subir', async () => {
      const r = await subirEvidencia(c.id, foto, descripcion);
      setFoto(null);
      setDescripcion('');
      setMensaje({ tipo: 'exito', texto: r.mensaje || 'Evidencia adjuntada.' });
      await refrescar();
      if (onCambio) onCambio();
    });

  // Mismas preguntas que el TUBO de la web (templates/gestion/agenda.html) antes de cerrar o marcar vencido
  async function confirmarMovimiento(estado) {
    if (estado === 'REALIZADO') {
      const sinFoto = c.evidencias.length === 0 ? ' Todavía no tiene foto de evidencia.' : '';
      return confirmar(
        `¿Marcar ${c.folio} como realizada?`,
        `La solicitud se cierra con la fecha de hoy y suma a la tasa de resolución.${sinFoto}`,
        'Sí, realizada',
      );
    }
    if (estado === 'VENCIDO') {
      return confirmar(
        `¿Pasar ${c.folio} a «Vencido»?`,
        'La fecha de compromiso pasó sin que se realizara. El cambio queda en el historial de la solicitud.',
        'Sí, vencida',
        { peligro: true },
      );
    }
    return true;
  }

  const mover = (estado) =>
    ejecutar(`mover-${estado}`, async () => {
      if (!(await confirmarMovimiento(estado))) return;
      await moverEstado(c.id, estado, observacion);
      setObservacion('');
      setMensaje({ tipo: 'exito', texto: `Compromiso movido a «${nombreEstado(estado)}».` });
      await refrescar();
      if (onCambio) onCambio();
    });

  const decidirAprobar = () =>
    ejecutar('aprobar', async () => {
      if (c.evidencias.length === 0 && !(await confirmar('¿Aprobar sin foto?', 'Este compromiso no tiene evidencia.', 'Sí, aprobar'))) {
        return;
      }
      const r = await aprobar(c.id);
      setDatos(r);
      setMensaje({ tipo: 'exito', texto: r.mensaje || 'Compromiso aprobado.' });
      if (onCambio) onCambio();
    });

  const decidirRechazar = () =>
    ejecutar('rechazar', async () => {
      const r = await rechazar(c.id, motivo);
      setDatos(r);
      setRechazando(false);
      setMotivo('');
      setMensaje({ tipo: 'exito', texto: r.mensaje || 'Compromiso rechazado.' });
      if (onCambio) onCambio();
    });

  if (cargando && !c) return <Cargando texto="Cargando el compromiso…" />;
  if (!c) {
    return (
      <View style={estilos.centro}>
        <Aviso tipo="error" texto={error ? error.message : 'No se pudo cargar.'} accion="Reintentar" onAccion={recargar} testID="error-detalle" />
      </View>
    );
  }

  const p = c.permisos || {};
  const otrosEstados = (p.estados_posibles || []).filter((e) => e !== 'REALIZADO');
  const vencida = c.vencida && c.estado !== 'REALIZADO';

  return (
    <View style={{ flex: 1 }}>
      <ScrollView
        style={{ backgroundColor: COLORES.fondo }}
        contentContainerStyle={[estilos.contenido, incrustado && { paddingTop: 12 }]}
        refreshControl={<RefreshControl refreshing={refrescando} onRefresh={refrescar} />}
        keyboardShouldPersistTaps="handled"
        testID="detalle"
      >
        <View style={estilos.cabecera}>
          {incrustado ? <Text style={estilos.folio}>{c.folio}</Text> : null}
          <Text style={estilos.titulo} testID="detalle-titulo">
            {c.titulo}
          </Text>
          <View style={estilos.insignias}>
            <Insignia texto={c.estado_nombre} colores={colorEstado(c.estado)} testID="detalle-estado" />
            <Insignia texto={c.corregida ? 'Corregido tras un rechazo' : c.validacion_nombre} colores={colorValidacion(c.validacion)} testID="detalle-validacion" />
            {c.plazo && c.estado !== 'REALIZADO' ? <Insignia texto={c.plazo.texto} colores={colorPlazo(c.plazo.clase)} /> : null}
            {insigniaPuntaje(c.puntua) ? (
              <Insignia texto={insigniaPuntaje(c.puntua).texto} colores={insigniaPuntaje(c.puntua).colores} testID="detalle-puntaje" />
            ) : null}
          </View>
        </View>

        <Aviso tipo={mensaje && mensaje.tipo} texto={mensaje && mensaje.texto} testID="mensaje-detalle" />

        {c.validacion === 'RECHAZADA' && c.motivo_rechazo ? (
          <Aviso
            tipo="error"
            testID="motivo-rechazo"
            texto={`Rechazado: ${c.motivo_rechazo}${p.subir_evidencia ? '. Sube una nueva foto para corregirlo.' : ''}`}
          />
        ) : null}
        {c.corregida && c.motivo_rechazo ? (
          <Aviso tipo="alerta" texto={`Se había rechazado por: ${c.motivo_rechazo}. El funcionario subió una nueva foto.`} />
        ) : null}
        {c.periodo && !c.periodo.abierto ? (
          <Aviso tipo="alerta" texto={`${c.periodo.nombre} está cerrado: solo lectura.`} />
        ) : null}

        {c.validacion !== 'PENDIENTE' && c.validada_por ? (
          <Aviso
            tipo={c.validacion === 'VALIDADA' ? 'exito' : 'error'}
            testID="validada-por"
            texto={`${c.validacion_nombre} por ${c.validada_por}${c.validada_en ? ` el ${fechaHora(c.validada_en)}` : ''}`}
          />
        ) : null}

        {/* ---------- Fotos de evidencia ---------- */}
        <Seccion titulo={`Evidencias (${c.evidencias.length})`}>
          {c.evidencias.length === 0 && !p.subir_evidencia ? <Text style={estilos.suave}>Sin fotos todavía.</Text> : null}
          <View style={estilos.fotos}>
            {c.evidencias.map((e) => (
              <View key={e.id} style={estilos.foto}>
                <FotoProtegida evidencia={e} onAmpliar={setAmpliada} urlWeb={c.url_web} />
              </View>
            ))}
          </View>
          {p.subir_evidencia ? (
            foto ? (
              <View style={{ gap: 8 }} testID="vista-previa">
                <Image source={{ uri: foto.uri }} style={estilos.previa} resizeMode="cover" accessibilityLabel="Foto por subir" />
                <Text style={estilos.etiqueta}>Descripción (opcional)</Text>
                <TextInput
                  testID="campo-descripcion"
                  style={estilos.campo}
                  value={descripcion}
                  onChangeText={setDescripcion}
                  maxLength={200}
                  placeholder="Ej.: pasaje despejado"
                />
                <View style={estilos.filaBotones}>
                  <View style={{ flex: 1 }}>
                    <Boton titulo="Descartar" variante="secundario" onPress={() => setFoto(null)} deshabilitado={!!ocupado} />
                  </View>
                  <View style={{ flex: 1 }}>
                    <Boton titulo="Subir foto" onPress={subir} cargando={ocupado === 'subir'} testID="boton-subir" />
                  </View>
                </View>
              </View>
            ) : (
              <View style={estilos.filaBotones}>
                <View style={{ flex: 1 }}>
                  <Boton titulo="Tomar foto" onPress={() => elegir('camara')} cargando={ocupado === 'camara'} deshabilitado={!!ocupado} testID="boton-camara" />
                </View>
                <View style={{ flex: 1 }}>
                  <Boton titulo="Galería" variante="secundario" onPress={() => elegir('galeria')} cargando={ocupado === 'galeria'} deshabilitado={!!ocupado} testID="boton-galeria" accessibilityLabel="Elegir de la galería" />
                </View>
              </View>
            )
          ) : null}
        </Seccion>

        {/* ---------- Aprobación (coordinación y delegado): después de las fotos, para verlas antes de decidir ---------- */}
        {p.aprobar ? (
          <Seccion titulo="Revisión de la evidencia">
            {insigniaPuntaje(c.puntua) ? (
              <View style={estilos.filaPuntaje}>
                <Text style={estilos.etiqueta}>Puntaje</Text>
                <Insignia texto={insigniaPuntaje(c.puntua).texto} colores={insigniaPuntaje(c.puntua).colores} testID="revision-puntaje" />
              </View>
            ) : null}
            {c.evidencias.length === 0 ? (
              <Aviso tipo="alerta" texto="Este compromiso todavía no tiene foto de evidencia." />
            ) : null}
            {!rechazando ? (
              <View style={estilos.filaBotones}>
                <View style={{ flex: 1 }}>
                  <Boton titulo="Aprobar" variante="exito" onPress={decidirAprobar} cargando={ocupado === 'aprobar'} deshabilitado={!!ocupado} testID="boton-aprobar" />
                </View>
                <View style={{ flex: 1 }}>
                  <Boton titulo="Rechazar" variante="peligro" onPress={() => setRechazando(true)} deshabilitado={!!ocupado} testID="boton-rechazar" />
                </View>
              </View>
            ) : (
              <View style={{ gap: 8 }}>
                <Text style={estilos.etiqueta}>Motivo del rechazo (lo verá el funcionario)</Text>
                <TextInput
                  testID="campo-motivo"
                  style={[estilos.campo, { minHeight: 80, textAlignVertical: 'top' }]}
                  multiline
                  value={motivo}
                  onChangeText={setMotivo}
                  placeholder="Ej.: la foto no muestra el pasaje despejado"
                  maxLength={300}
                />
                <Aviso tipo="alerta" texto="La actividad dejará de sumar puntaje." testID="aviso-puntaje" />
                <View style={estilos.filaBotones}>
                  <View style={{ flex: 1 }}>
                    <Boton titulo="Cancelar" variante="secundario" onPress={() => { setRechazando(false); setMotivo(''); }} deshabilitado={!!ocupado} />
                  </View>
                  <View style={{ flex: 1 }}>
                    <Boton titulo="Confirmar rechazo" variante="peligroLleno" onPress={decidirRechazar} cargando={ocupado === 'rechazar'} testID="boton-confirmar-rechazo" />
                  </View>
                </View>
              </View>
            )}
          </Seccion>
        ) : null}
        {/* ---------- Mover en el TUBO (responsable) ---------- */}
        {p.mover && (p.estados_posibles || []).length ? (
          <Seccion titulo="Avance">
            <TextInput
              testID="campo-observacion"
              style={estilos.campo}
              value={observacion}
              onChangeText={setObservacion}
              placeholder="Observación: respuesta al vecino o motivo del atraso (opcional)"
              maxLength={300}
            />
            {p.estados_posibles.includes('REALIZADO') ? (
              <Boton titulo="Marcar realizado" variante="exito" onPress={() => mover('REALIZADO')} cargando={ocupado === 'mover-REALIZADO'} deshabilitado={!!ocupado} testID="boton-realizado" />
            ) : null}
            {otrosEstados.length ? (
              <View style={estilos.filaEstados}>
                <Text style={estilos.suave}>Mover a:</Text>
                {otrosEstados.map((e) => (
                  <Boton key={e} pequeno variante="secundario" titulo={nombreEstado(e)} onPress={() => mover(e)} cargando={ocupado === `mover-${e}`} deshabilitado={!!ocupado} testID={`boton-mover-${e}`} />
                ))}
              </View>
            ) : null}
          </Seccion>
        ) : null}

        {/* ---------- Datos ---------- */}
        <Seccion titulo="Datos">
          <View style={estilos.datos}>
            <Dato etiqueta="Fecha de compromiso" valor={`${fecha(c.fecha_compromiso)}${vencida ? ' (vencido)' : ''}`} />
            <Dato etiqueta="Fecha de ingreso" valor={fecha(c.fecha)} />
            <Dato etiqueta="Cierre" valor={c.fecha_cierre ? fecha(c.fecha_cierre) : null} />
            <Dato etiqueta="Responsable" valor={c.responsable && c.responsable.nombre} />
            <Dato etiqueta="Delegación" valor={c.delegacion && c.delegacion.nombre} />
            <Dato etiqueta="Ítem de la matriz" valor={c.item && `${c.item.codigo} · ${c.item.nombre}`} />
            <Dato etiqueta="Lugar" valor={c.lugar} />
            <Dato etiqueta="Organización" valor={c.organizacion} />
            <Dato etiqueta="Área de apoyo" valor={c.area_apoyo} />
            <Dato etiqueta="Origen" valor={c.origen} />
          </View>
          <Dato etiqueta="Detalle" valor={c.descripcion} />
        </Seccion>

        {c.url_web ? (
          <View style={{ marginBottom: 12 }}>
            <Boton titulo="Ver en la web" variante="secundario" onPress={() => Linking.openURL(c.url_web)} testID="boton-ver-web" />
          </View>
        ) : null}

        {c.historial && c.historial.length ? (
          <Seccion titulo="Historial">
            {c.historial.map((h, i) => (
              <View key={`${h.fecha}-${i}`} style={estilos.historia}>
                <Text style={estilos.historiaTitulo}>
                  {h.estado_anterior ? `${nombreEstado(h.estado_anterior)} → ` : ''}
                  {nombreEstado(h.estado_nuevo)}
                </Text>
                <Text style={estilos.suave}>
                  {fechaHora(h.fecha)}
                  {h.usuario ? ` · ${h.usuario}` : ''}
                </Text>
                {h.observacion ? <Text style={estilos.historiaObs}>{h.observacion}</Text> : null}
              </View>
            ))}
          </Seccion>
        ) : null}
      </ScrollView>

      <Modal visible={!!ampliada} transparent animationType="fade" onRequestClose={() => setAmpliada(null)} supportedOrientations={['portrait', 'landscape']}>
        <FotoAmpliada evidencia={ampliada} onCerrar={() => setAmpliada(null)} />
      </Modal>
    </View>
  );
}

const estilos = StyleSheet.create({
  contenido: { padding: 16, gap: 4, width: '100%', maxWidth: 900, alignSelf: 'center' },
  centro: { flex: 1, padding: 16, justifyContent: 'center' },
  cabecera: { gap: 6, marginBottom: 6 },
  folio: { fontSize: 13, fontWeight: '700', color: COLORES.suave, letterSpacing: 0.3 },
  titulo: { fontSize: 21, fontWeight: '700', color: COLORES.texto },
  insignias: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  filaPuntaje: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  filaBotones: { flexDirection: 'row', gap: 10 },
  filaEstados: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  fotos: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  foto: { flexGrow: 1, flexBasis: 260, maxWidth: '100%' },
  previa: { width: '100%', aspectRatio: 4 / 3, borderRadius: 10, backgroundColor: COLORES.grisFondo },
  etiqueta: { fontSize: 14, fontWeight: '600', color: COLORES.texto },
  campo: {
    borderWidth: 1,
    borderColor: COLORES.borde,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    minHeight: 46,
    fontSize: 15,
    color: COLORES.texto,
    backgroundColor: '#fff',
  },
  datos: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 10, columnGap: 18 },
  suave: { fontSize: 13, color: COLORES.suave },
  historia: { borderLeftWidth: 3, borderLeftColor: COLORES.borde, paddingLeft: 10, paddingVertical: 2 },
  historiaTitulo: { fontSize: 14, fontWeight: '600', color: COLORES.texto },
  historiaObs: { fontSize: 14, color: COLORES.texto },
});
