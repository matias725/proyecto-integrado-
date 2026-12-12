/* Simulaciones de los módulos nativos que no existen al correr las pruebas en Node. */

// Almacén seguro en memoria (expo-secure-store)
jest.mock('expo-secure-store', () => {
  const datos = new Map();
  return {
    __datos: datos,
    getItemAsync: jest.fn(async (k) => (datos.has(k) ? datos.get(k) : null)),
    setItemAsync: jest.fn(async (k, v) => {
      datos.set(k, v);
    }),
    deleteItemAsync: jest.fn(async (k) => {
      datos.delete(k);
    }),
  };
});

jest.mock('expo-image-picker', () => ({
  requestCameraPermissionsAsync: jest.fn(async () => ({ granted: true })),
  requestMediaLibraryPermissionsAsync: jest.fn(async () => ({ granted: true })),
  launchCameraAsync: jest.fn(async () => ({ canceled: false, assets: [{ uri: 'file:///camara.jpg', width: 4000, height: 3000 }] })),
  launchImageLibraryAsync: jest.fn(async () => ({ canceled: false, assets: [{ uri: 'file:///galeria.jpg', width: 1200, height: 900 }] })),
}));

jest.mock('expo-image-manipulator', () => {
  const contexto = {
    resize: jest.fn(() => contexto),
    renderAsync: jest.fn(async () => ({
      saveAsync: jest.fn(async () => ({ uri: 'file:///reducida.jpg', width: 1600, height: 1200 })),
    })),
  };
  return {
    __contexto: contexto,
    SaveFormat: { JPEG: 'jpeg', PNG: 'png' },
    ImageManipulator: { manipulate: jest.fn(() => contexto) },
  };
});

// FormData de React Native (el de Node convierte el archivo {uri, name, type} en texto)
global.FormData = require('react-native/Libraries/Network/FormData').default;

// Márgenes seguros fijos (sin esto SafeAreaProvider no dibuja nada en las pruebas)
jest.mock('react-native-safe-area-context', () => require('react-native-safe-area-context/jest/mock').default);

// Confirmaciones (Alert.alert): por defecto la persona confirma; cada prueba puede simular «Cancelar»
jest.mock('./src/util/confirmar', () => ({ confirmar: jest.fn(async () => true) }));
