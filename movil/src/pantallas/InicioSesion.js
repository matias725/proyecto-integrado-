/** Pantalla 1 · Inicio de sesión (POST /sesion/). Usuario o correo y contraseña; guarda solo el token. */
import { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView,
  Linking,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { cambiarServidor, direccionWeb, probarConexion, servidor, SERVIDOR_POR_DEFECTO } from '../api/cliente';
import { Aviso, Boton } from '../componentes/basicos';
import { useSesion } from '../sesion/Sesion';
import { COLORES } from '../util/formato';

export default function InicioSesion() {
  const { entrar, aviso } = useSesion();
  const [usuario, setUsuario] = useState('');
  const [clave, setClave] = useState('');
  const [verClave, setVerClave] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [opciones, setOpciones] = useState(false);
  const [direccion, setDireccion] = useState('');
  const [estadoServidor, setEstadoServidor] = useState(null);

  useEffect(() => {
    servidor().then(setDireccion);
  }, []);

  async function enviar() {
    setError(null);
    if (!usuario.trim() || !clave) {
      setError('Escribe tu usuario (o correo) y tu contraseña.');
      return;
    }
    setEnviando(true);
    try {
      await entrar(usuario, clave);
    } catch (e) {
      setError(e.message);
      setClave('');
      setEnviando(false);
    }
  }

  async function guardarServidor() {
    setEstadoServidor({ tipo: 'info', texto: 'Probando la conexión…' });
    let s;
    try {
      s = await cambiarServidor(direccion);
    } catch (e) {
      setEstadoServidor({ tipo: 'error', texto: e.message });
      return;
    }
    setDireccion(s);
    try {
      const r = await probarConexion();
      setEstadoServidor({ tipo: 'exito', texto: `Conectado: ${r.api} (${r.sistema}).` });
    } catch (e) {
      setEstadoServidor({ tipo: 'error', texto: e.message });
    }
  }

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={estilos.fondo} keyboardShouldPersistTaps="handled">
        <View style={estilos.caja}>
          <View style={estilos.marca}>
            <Text style={estilos.sigla}>SGR</Text>
            <Text style={estilos.nombre}>Municipalidad de La Serena</Text>
            <Text style={estilos.subtitulo}>Compromisos y evidencias en terreno</Text>
          </View>

          <Aviso tipo="alerta" texto={aviso} testID="aviso-sesion" />
          <Aviso tipo="error" texto={error} testID="error-inicio" />

          <Text style={estilos.etiqueta}>Usuario o correo</Text>
          <TextInput
            testID="campo-usuario"
            style={estilos.campo}
            value={usuario}
            onChangeText={setUsuario}
            autoCapitalize="none"
            autoCorrect={false}
            autoComplete="username"
            textContentType="username"
            keyboardType="email-address"
            returnKeyType="next"
            placeholder="ej.: bcastillo"
            accessibilityLabel="Usuario o correo"
          />

          <Text style={estilos.etiqueta}>Contraseña</Text>
          <View style={estilos.filaClave}>
            <TextInput
              testID="campo-clave"
              style={[estilos.campo, { flex: 1 }]}
              value={clave}
              onChangeText={setClave}
              secureTextEntry={!verClave}
              autoCapitalize="none"
              autoComplete="password"
              textContentType="password"
              returnKeyType="go"
              onSubmitEditing={enviar}
              accessibilityLabel="Contraseña"
            />
            <Pressable
              onPress={() => setVerClave((v) => !v)}
              accessibilityRole="button"
              accessibilityLabel={verClave ? 'Ocultar contraseña' : 'Mostrar contraseña'}
              style={estilos.ojo}
            >
              <Text style={{ color: COLORES.primario, fontWeight: '600' }}>{verClave ? 'Ocultar' : 'Ver'}</Text>
            </Pressable>
          </View>

          <Boton titulo="Ingresar" onPress={enviar} cargando={enviando} testID="boton-ingresar" />

          <Text style={estilos.ayuda}>Usa la misma cuenta del sistema web.</Text>
          <Pressable
            onPress={async () => Linking.openURL(await direccionWeb('/recuperar/'))}
            accessibilityRole="link"
            testID="enlace-recuperar"
          >
            <Text style={estilos.enlace}>¿Olvidaste tu contraseña? Recupérala en la web</Text>
          </Pressable>

          <Pressable onPress={() => setOpciones((v) => !v)} accessibilityRole="button" testID="boton-opciones">
            <Text style={estilos.enlace}>{opciones ? 'Ocultar opciones del servidor' : 'Opciones del servidor'}</Text>
          </Pressable>
          {opciones ? (
            <View style={{ gap: 8 }}>
              <Text style={estilos.etiqueta}>Dirección de la API</Text>
              <TextInput
                testID="campo-servidor"
                style={estilos.campo}
                value={direccion}
                onChangeText={setDireccion}
                autoCapitalize="none"
                autoCorrect={false}
                keyboardType="url"
                placeholder={SERVIDOR_POR_DEFECTO}
              />
              <Text style={estilos.ayuda}>
                Úsalo solo si el servidor cambió de dirección (por ejemplo, al reiniciar el laboratorio de AWS).
              </Text>
              <Boton titulo="Guardar y probar conexión" variante="secundario" onPress={guardarServidor} testID="boton-servidor" />
              {estadoServidor ? <Aviso tipo={estadoServidor.tipo} texto={estadoServidor.texto} testID="estado-servidor" /> : null}
            </View>
          ) : null}
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const estilos = StyleSheet.create({
  fondo: { flexGrow: 1, justifyContent: 'center', padding: 20, backgroundColor: COLORES.fondo },
  caja: {
    width: '100%',
    maxWidth: 440,
    alignSelf: 'center',
    backgroundColor: COLORES.tarjeta,
    borderRadius: 16,
    padding: 22,
    gap: 10,
    borderWidth: 1,
    borderColor: COLORES.borde,
  },
  marca: { alignItems: 'center', marginBottom: 8, gap: 2 },
  sigla: { fontSize: 40, fontWeight: '800', color: COLORES.primario, letterSpacing: 2 },
  nombre: { fontSize: 16, fontWeight: '600', color: COLORES.texto },
  subtitulo: { fontSize: 14, color: COLORES.suave },
  etiqueta: { fontSize: 14, fontWeight: '600', color: COLORES.texto },
  campo: {
    borderWidth: 1,
    borderColor: COLORES.borde,
    borderRadius: 10,
    paddingHorizontal: 12,
    minHeight: 48,
    fontSize: 16,
    color: COLORES.texto,
    backgroundColor: '#fff',
  },
  filaClave: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  ojo: { paddingHorizontal: 10, minHeight: 48, justifyContent: 'center' },
  ayuda: { fontSize: 13, color: COLORES.suave, lineHeight: 18 },
  enlace: { color: COLORES.primario, fontSize: 14, fontWeight: '600', paddingVertical: 6 },
});
