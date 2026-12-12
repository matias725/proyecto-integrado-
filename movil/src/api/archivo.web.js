/** Versión web (desarrollo y capturas): el navegador necesita el contenido como Blob con nombre de archivo. */
export async function parteArchivo(foto) {
  const blob = await (await fetch(foto.uri)).blob();
  return { valor: blob, nombre: foto.nombre || 'evidencia.jpg' };
}
