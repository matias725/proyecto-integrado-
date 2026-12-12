/** Versión web (desarrollo y capturas): el navegador no tiene Alert de React Native, se usa window.confirm. */
export async function confirmar(titulo, texto) {
  return window.confirm(`${titulo}\n\n${texto}`);
}
