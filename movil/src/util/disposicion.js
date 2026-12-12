/**
 * Teléfono o tablet según el ancho disponible (no según el modelo): una tablet en vertical angosta
 * o una ventana dividida se comportan como teléfono; un teléfono grande en horizontal, como tablet.
 */
import { useWindowDimensions } from 'react-native';

export const ANCHO_TABLET = 768;

export function esAncho(ancho) {
  return ancho >= ANCHO_TABLET;
}

export function useDisposicion() {
  const { width, height } = useWindowDimensions();
  const tablet = esAncho(width);
  return {
    ancho: width,
    alto: height,
    tablet,
    horizontal: width > height,
    // columnas para las cifras de la pantalla de inicio
    columnas: width >= 1000 ? 4 : width >= 600 ? 3 : 2,
    // en pantallas anchas el contenido de una sola columna no se estira de borde a borde
    anchoContenido: tablet ? Math.min(width, 900) : width,
  };
}
