/**
 * Solo para la versión web (desarrollo y capturas): el navegador no tiene almacén seguro,
 * así que el token vive en sessionStorage y se pierde al cerrar la pestaña. La app real es la de Android/iOS.
 */
export const leer = async (clave) => window.sessionStorage.getItem(clave);
export const guardar = async (clave, valor) => window.sessionStorage.setItem(clave, valor);
export const borrar = async (clave) => window.sessionStorage.removeItem(clave);
