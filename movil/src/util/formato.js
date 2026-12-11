/** Textos, fechas y colores compartidos por las pantallas (mismos colores que el TUBO de la web). */

export const ESTADOS = [
  { codigo: 'INGRESADO', nombre: 'Ingresado' },
  { codigo: 'PENDIENTE', nombre: 'Pendiente' },
  { codigo: 'EN_PROCESO', nombre: 'En proceso' },
  { codigo: 'VENCIDO', nombre: 'Vencido' },
  { codigo: 'REALIZADO', nombre: 'Realizado' },
];

export const COLORES = {
  primario: '#0b4f8a',
  primarioOscuro: '#083a66',
  fondo: '#f2f5f9',
  tarjeta: '#ffffff',
  borde: '#d8dee6',
  texto: '#1d2733',
  suave: '#5b6b7c',
  rojo: '#b42318',
  rojoFondo: '#fde8e6',
  ambar: '#9a5b00',
  ambarFondo: '#fff3d6',
  verde: '#1a7f37',
  verdeFondo: '#e3f5e8',
  azulFondo: '#e4eef9',
  gris: '#6b7785',
  grisFondo: '#eceff3',
};

const COLOR_ESTADO = {
  INGRESADO: [COLORES.gris, COLORES.grisFondo],
  PENDIENTE: [COLORES.ambar, COLORES.ambarFondo],
  EN_PROCESO: [COLORES.primario, COLORES.azulFondo],
  VENCIDO: [COLORES.rojo, COLORES.rojoFondo],
  REALIZADO: [COLORES.verde, COLORES.verdeFondo],
};

const COLOR_VALIDACION = {
  PENDIENTE: [COLORES.ambar, COLORES.ambarFondo],
  VALIDADA: [COLORES.verde, COLORES.verdeFondo],
  RECHAZADA: [COLORES.rojo, COLORES.rojoFondo],
};

const COLOR_PLAZO = {
  vencido: [COLORES.rojo, COLORES.rojoFondo],
  hoy: [COLORES.ambar, COLORES.ambarFondo],
  proximo: [COLORES.ambar, COLORES.ambarFondo],
};

const gris = [COLORES.gris, COLORES.grisFondo];

export const colorEstado = (codigo) => COLOR_ESTADO[codigo] || gris;
export const colorValidacion = (codigo) => COLOR_VALIDACION[codigo] || gris;
export const colorPlazo = (clase) => COLOR_PLAZO[clase] || gris;

export function nombreEstado(codigo) {
  const e = ESTADOS.find((x) => x.codigo === codigo);
  return e ? e.nombre : codigo || '';
}

/** "2026-12-05" o "2026-12-05T11:52:03+00:00" → "05-12-2026" (formato chileno). */
export function fecha(valor) {
  if (!valor) return '—';
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(valor));
  if (!m) return String(valor);
  return `${m[3]}-${m[2]}-${m[1]}`;
}

/** Fecha y hora local del teléfono: "14-12-2026 08:52". */
export function fechaHora(valor) {
  if (!valor) return '—';
  const d = new Date(valor);
  if (Number.isNaN(d.getTime())) return fecha(valor);
  const dos = (n) => String(n).padStart(2, '0');
  return `${dos(d.getDate())}-${dos(d.getMonth() + 1)}-${d.getFullYear()} ${dos(d.getHours())}:${dos(d.getMinutes())}`;
}

export function tamano(bytes) {
  if (bytes === null || bytes === undefined) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1).replace('.', ',')} MB`;
}

export function plural(n, singular, varios) {
  return `${n} ${n === 1 ? singular : varios}`;
}

/** Primer nombre para el saludo: "Bruno Castillo Peña" → "Bruno". */
export function primerNombre(nombre) {
  return String(nombre || '').trim().split(/\s+/)[0] || '';
}
