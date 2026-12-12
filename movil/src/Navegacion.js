/**
 * Navegación de la app.
 * - Sin sesión: inicio de sesión.
 * - Con sesión: pestañas Inicio · Compromisos · Validación (solo quien aprueba) · Cuenta, como el menú de la web.
 *   Compromisos y Validación abren el detalle encima (teléfono) o al lado (tablet).
 */
import { useEffect } from 'react';
import { Text, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { NavigationContainer, DefaultTheme } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';

import { Aviso, Boton, Cargando } from './componentes/basicos';
import { apruebaEvidencias, useSesion, veCompromisos } from './sesion/Sesion';
import { avisarCambio, escucharCambios } from './util/cambios';
import { COLORES } from './util/formato';
import Cuenta from './pantallas/Cuenta';
import DetalleCompromiso from './pantallas/DetalleCompromiso';
import Inicio from './pantallas/Inicio';
import InicioSesion from './pantallas/InicioSesion';
import ListaCompromisos from './pantallas/ListaCompromisos';

const Pila = createNativeStackNavigator();
const Pestanas = createBottomTabNavigator();

const tema = {
  ...DefaultTheme,
  colors: { ...DefaultTheme.colors, primary: COLORES.primario, background: COLORES.fondo, card: '#fff', text: COLORES.texto, border: COLORES.borde },
};

const cabecera = {
  headerStyle: { backgroundColor: COLORES.primario },
  headerTintColor: '#fff',
  headerTitleStyle: { fontWeight: '700' },
};

function PantallaDetalle({ route }) {
  return <DetalleCompromiso id={route.params.id} onCambio={avisarCambio} />;
}

function PilaCompromisos() {
  return (
    <Pila.Navigator screenOptions={cabecera}>
      <Pila.Screen name="ListaCompromisos" options={{ title: 'Compromisos' }}>
        {(props) => <ListaCompromisos {...props} modo="compromisos" />}
      </Pila.Screen>
      <Pila.Screen name="DetalleCompromiso" component={PantallaDetalle} options={({ route: r }) => ({ title: r.params.folio || 'Compromiso', headerBackTitle: 'Volver' })} />
    </Pila.Navigator>
  );
}

function PilaAprobaciones() {
  return (
    <Pila.Navigator screenOptions={cabecera}>
      <Pila.Screen name="ListaAprobaciones" options={{ title: 'Validación' }}>
        {(props) => <ListaCompromisos {...props} modo="aprobaciones" />}
      </Pila.Screen>
      <Pila.Screen name="DetalleCompromiso" component={PantallaDetalle} options={({ route: r }) => ({ title: r.params.folio || 'Revisión', headerBackTitle: 'Volver' })} />
    </Pila.Navigator>
  );
}

function PantallaInicio(props) {
  // el inicio también se actualiza al volver si se cambió un compromiso
  const { navigation } = props;
  useEffect(() => {
    let sucio = false;
    const quitar = escucharCambios(() => (sucio = true));
    const alEnfocar = navigation.addListener('focus', () => {
      if (sucio) {
        sucio = false;
        navigation.setParams({ recarga: Date.now() });
      }
    });
    return () => {
      quitar();
      alEnfocar();
    };
  }, [navigation]);
  const clave = (props.route.params && props.route.params.recarga) || 'inicio';
  return <Inicio key={clave} {...props} />;
}

// Íconos parecidos a los de la web (Bootstrap Icons), de @expo/vector-icons (incluido en Expo Go)
function Icono({ nombre, color, size }) {
  return <Ionicons name={nombre} size={size || 24} color={color} />;
}

function Principal() {
  const { usuario } = useSesion();
  const aprueba = apruebaEvidencias(usuario);
  const margenes = useSafeAreaInsets();
  return (
    <Pestanas.Navigator
      screenOptions={{
        ...cabecera,
        tabBarActiveTintColor: COLORES.primario,
        tabBarInactiveTintColor: COLORES.suave,
        tabBarLabelStyle: { fontSize: 12, fontWeight: '600' },
        // altura fija con espacio para ícono y texto, más la franja del gesto de inicio del iPhone
        tabBarStyle: { height: 62 + margenes.bottom, paddingTop: 6, paddingBottom: 6 + margenes.bottom },
      }}
    >
      <Pestanas.Screen name="Inicio" component={PantallaInicio} options={{ title: 'Inicio', headerTitle: 'SGR La Serena', tabBarIcon: ({ color, size }) => <Icono nombre="home-outline" color={color} size={size} /> }} />
      {veCompromisos(usuario) ? (
        <Pestanas.Screen name="Compromisos" component={PilaCompromisos} options={{ headerShown: false, tabBarIcon: ({ color, size }) => <Icono nombre="list-outline" color={color} size={size} /> }} />
      ) : null}
      {aprueba ? (
        <Pestanas.Screen name="PorAprobar" component={PilaAprobaciones} options={{ title: 'Validación', headerShown: false, tabBarIcon: ({ color, size }) => <Icono nombre="checkmark-done-outline" color={color} size={size} /> }} />
      ) : null}
      <Pestanas.Screen name="Cuenta" component={Cuenta} options={{ title: 'Cuenta', headerTitle: 'Mi cuenta', tabBarIcon: ({ color, size }) => <Icono nombre="person-circle-outline" color={color} size={size} /> }} />
    </Pestanas.Navigator>
  );
}

function SinConexion() {
  const { aviso, revisar, salir } = useSesion();
  return (
    <View style={{ flex: 1, justifyContent: 'center', padding: 24, gap: 12, backgroundColor: COLORES.fondo }} testID="sin-conexion">
      <Text style={{ fontSize: 20, fontWeight: '700', color: COLORES.texto, textAlign: 'center' }}>Sin conexión con el servidor</Text>
      <Aviso tipo="alerta" texto={aviso} />
      <Boton titulo="Reintentar" onPress={revisar} testID="boton-reintentar" />
      <Boton titulo="Cerrar sesión" variante="secundario" onPress={() => salir()} />
    </View>
  );
}

export default function Navegacion() {
  const { estado } = useSesion();
  if (estado === 'revisando') return <Cargando texto="Abriendo SGR…" />;
  if (estado === 'sin_conexion') return <SinConexion />;
  return (
    <NavigationContainer theme={tema}>
      <StatusBar style={estado === 'con_sesion' ? 'light' : 'dark'} />
      {estado === 'con_sesion' ? (
        <Principal />
      ) : (
        <Pila.Navigator screenOptions={{ headerShown: false }}>
          <Pila.Screen name="InicioSesion" component={InicioSesion} />
        </Pila.Navigator>
      )}
    </NavigationContainer>
  );
}
