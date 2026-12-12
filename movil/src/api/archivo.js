/** Parte «archivo» del multipart: en Android e iOS, fetch lee el archivo local a partir de {uri, name, type}. */
export async function parteArchivo(foto) {
  return { valor: { uri: foto.uri, name: foto.nombre || 'evidencia.jpg', type: foto.tipo || 'image/jpeg' } };
}
