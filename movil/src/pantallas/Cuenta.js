/** Pantalla 6 · Mi cuenta y cerrar sesión (DELETE /sesion/: invalida el token en el servidor y lo borra del teléfono). */
import { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text } from 'react-native';

import { servidor } from '../api/cliente';
import { Boton, Dato, Seccion } from '../componentes/basicos';
import { useSesion } from '../sesion/Sesion';
import { COLORES, fecha } from '../util/formato';
import configuracion from '../../app.json';

export default function Cuenta() {
  const { usuario, periodo, salir } = useSesion();
  const [saliendo, setSaliendo] = useState(false);
  const [direccion, setDireccion] = useState('');

  useEffect(() => {
    servidor().then(setDireccion);
  }, []);

  const permisos = [
    usuario.puede.ver_compromisos && 'Ver compromisos',
    usuario.puede.subir_evidencias && 'Subir evidencias',
    usuario.puede.mover_compromisos && 'Mover en el TUBO',
    usuario.puede.aprobar && 'Aprobar o rechazar evidencias',
  ].filter(Boolean);

  const version = configuracion.expo.version;

  return (
    <ScrollView style={{ backgroundColor: COLORES.fondo }} contentContainerStyle={estilos.contenido}>
      <Seccion titulo="Mi cuenta">
        <Text style={estilos.nombre} testID="cuenta-nombre">
          {usuario.nombre}
        </Text>
        <Dato etiqueta="Usuario" valor={usuario.usuario} />
        <Dato etiqueta="Perfil" valor={usuario.rol.nombre} />
        <Dato etiqueta="Cargo" valor={usuario.cargo} />
        <Dato etiqueta="Delegaciones" valor={usuario.delegaciones.map((d) => d.nombre).join(', ') || 'Todas'} />
        <Dato etiqueta="En la app puede" valor={permisos.join(' · ') || 'Solo consultar'} />
      </Seccion>
      {periodo ? (
        <Seccion titulo="Período vigente">
          <Dato etiqueta={periodo.nombre} valor={`${fecha(periodo.inicio)} al ${fecha(periodo.termino)} · ${periodo.abierto ? 'abierto' : 'cerrado'}`} />
        </Seccion>
      ) : null}
      <Seccion titulo="Aplicación">
        <Dato etiqueta="Servidor" valor={direccion} />
        <Dato etiqueta="Versión" valor={`SGR móvil ${version}`} />
      </Seccion>
      <Boton
        titulo="Cerrar sesión"
        variante="peligro"
        cargando={saliendo}
        testID="boton-salir"
        onPress={async () => {
          setSaliendo(true);
          await salir();
        }}
      />
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  contenido: { padding: 16, gap: 4, width: '100%', maxWidth: 640, alignSelf: 'center' },
  nombre: { fontSize: 20, fontWeight: '700', color: COLORES.texto },
});
