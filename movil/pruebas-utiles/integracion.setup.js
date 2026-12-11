/* Entorno de las pruebas de integración: fetch real de Node, token en memoria y FormData como en el teléfono. */
const fs = require('fs');

jest.mock('expo-secure-store', () => {
  const datos = new Map();
  return {
    getItemAsync: async (k) => (datos.has(k) ? datos.get(k) : null),
    setItemAsync: async (k, v) => void datos.set(k, v),
    deleteItemAsync: async (k) => void datos.delete(k),
  };
});

// En el teléfono FormData acepta {uri, name, type} y React Native lee el archivo.
// En Node se lee el archivo del disco para enviar el mismo multipart.
const FormDataNode = globalThis.FormData;
class FormDataComoTelefono extends FormDataNode {
  append(nombre, valor, ...resto) {
    if (valor && typeof valor === 'object' && valor.uri) {
      const ruta = valor.uri.replace(/^file:\/\//, '');
      const blob = new Blob([fs.readFileSync(ruta)], { type: valor.type });
      return super.append(nombre, blob, valor.name);
    }
    return super.append(nombre, valor, ...resto);
  }
}
globalThis.FormData = FormDataComoTelefono;

process.env.EXPO_PUBLIC_SGR_API = process.env.SGR_API_PRUEBAS || 'http://127.0.0.1:8000/api/v1';
