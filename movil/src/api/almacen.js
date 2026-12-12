/**
 * Dónde se guarda el token: expo-secure-store (Keychain en iPhone/iPad, Keystore en Android).
 * La versión web (almacen.web.js) existe solo para desarrollo y capturas de pantalla.
 */
import * as SecureStore from 'expo-secure-store';

export const leer = (clave) => SecureStore.getItemAsync(clave);
export const guardar = (clave, valor) => SecureStore.setItemAsync(clave, valor);
export const borrar = (clave) => SecureStore.deleteItemAsync(clave);
