import { SafeAreaProvider } from 'react-native-safe-area-context';

import Navegacion from './src/Navegacion';
import { ProveedorSesion } from './src/sesion/Sesion';

export default function App() {
  return (
    <SafeAreaProvider>
      <ProveedorSesion>
        <Navegacion />
      </ProveedorSesion>
    </SafeAreaProvider>
  );
}
