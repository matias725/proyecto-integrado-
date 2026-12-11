/**
 * Tomar o elegir una foto y reducirla para que pese menos de 2 MB (límite del servidor).
 * 1600 px de ancho y calidad 0,7 dejan una foto de teléfono en unos 300–600 KB.
 */
import * as ImagePicker from 'expo-image-picker';
import { ImageManipulator, SaveFormat } from 'expo-image-manipulator';

export const ANCHO_MAXIMO = 1600;
export const CALIDAD = 0.7;
export const TAMANO_MAXIMO = 2 * 1024 * 1024;

export class ErrorFoto extends Error {
  constructor(mensaje, codigo) {
    super(mensaje);
    this.name = 'ErrorFoto';
    this.codigo = codigo;
  }
}

/** Ancho final: nunca agranda una foto pequeña. */
export function anchoReducido(ancho) {
  if (!ancho || ancho <= ANCHO_MAXIMO) return null; // no hace falta cambiar el tamaño
  return ANCHO_MAXIMO;
}

/** Reduce y guarda como JPG. Devuelve {uri, nombre, tipo, ancho, alto}. */
export async function reducir(uri, ancho) {
  const contexto = ImageManipulator.manipulate(uri);
  const nuevoAncho = anchoReducido(ancho);
  if (nuevoAncho) contexto.resize({ width: nuevoAncho });
  const imagen = await contexto.renderAsync();
  const resultado = await imagen.saveAsync({ compress: CALIDAD, format: SaveFormat.JPEG });
  return { uri: resultado.uri, nombre: 'evidencia.jpg', tipo: 'image/jpeg', ancho: resultado.width, alto: resultado.height };
}

/**
 * Abre la cámara (`origen = 'camara'`) o la galería (`'galeria'`).
 * Devuelve la foto reducida, o null si la persona canceló.
 */
export async function obtenerFoto(origen = 'camara') {
  const desdeCamara = origen === 'camara';
  const permiso = desdeCamara
    ? await ImagePicker.requestCameraPermissionsAsync()
    : await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!permiso.granted) {
    throw new ErrorFoto(
      desdeCamara
        ? 'La app necesita permiso para usar la cámara. Actívalo en los ajustes del teléfono.'
        : 'La app necesita permiso para ver tus fotos. Actívalo en los ajustes del teléfono.',
      'permiso',
    );
  }
  const abrir = desdeCamara ? ImagePicker.launchCameraAsync : ImagePicker.launchImageLibraryAsync;
  const resultado = await abrir({ mediaTypes: ['images'], quality: 0.8, allowsEditing: false });
  if (resultado.canceled || !resultado.assets || !resultado.assets.length) return null;
  const elegida = resultado.assets[0];
  return reducir(elegida.uri, elegida.width);
}
