/**
 * Aviso simple entre pantallas: cuando el detalle sube una foto, mueve o aprueba un compromiso,
 * las listas y el inicio se recargan al volver a verse (en el teléfono son pantallas separadas).
 */
const oyentes = new Set();

export function avisarCambio() {
  oyentes.forEach((fn) => fn());
}

export function escucharCambios(fn) {
  oyentes.add(fn);
  return () => oyentes.delete(fn);
}
