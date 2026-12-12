/** Textos, fechas y colores compartidos por las pantallas (mismos colores y estados que la web y su TUBO). */

export const ESTADOS = [
  { codigo: 'INGRESADO', nombre: 'Ingresado' },
  { codigo: 'PENDIENTE', nombre: 'Pendiente' },
  { codigo: 'EN_PROCESO', nombre: 'En proceso' },
  { codigo: 'VENCIDO', nombre: 'Vencido' },
  { codigo: 'REALIZADO', nombre: 'Realizado' },
];

// Mismos valores que la web (static/css/sgr.css, bloque :root)
export const COLORES = {
  primario: '#920000', // --inst (rojo institucional)
  primarioOscuro: '#6E0000', // --inst-oscuro
  primarioSuave: '#F8E9E9', // --inst-suave
  fondo: '#F4F4F4', // --fondo
  tarjeta: '#FFFFFF', // --superficie
  borde: '#D9D9D9', // --linea
  texto: '#222222', // --tinta
  suave: '#6B6B6B', // --tinta-tenue
  rojo: '#B3261E',
  rojoFondo: '#F9E8E7',
  rojoBorde: '#E3A9A5', // borde de la tarjeta vencida del TUBO
  ambar: '#9A5B00',
  ambarFondo: '#FBF1E1',
  verde: '#2E7D4F',
  verdeFondo: '#E7F2EC',
  azul: '#24486E', // avisos informativos
  azulFondo: '#EAF1F8',
  gris: '#4F4F4F', // --tinta-media
  grisFondo: '#ECECEC', // --linea-suave
};

// Como las columnas del TUBO de la web: Pendiente rojo, En proceso ámbar
const COLOR_ESTADO = {
  INGRESADO: [COLORES.gris, COLORES.grisFondo],
  PENDIENTE: [COLORES.rojo, COLORES.rojoFondo],
  EN_PROCESO: [COLORES.ambar, COLORES.ambarFondo],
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

// Semáforo del cumplimiento que entrega la API (GET /resumen/ → cumplimiento.color), como el tablero de la web
const COLOR_SEMAFORO = {
  verde: [COLORES.verde, COLORES.verdeFondo],
  ambar: [COLORES.ambar, COLORES.ambarFondo],
  rojo: [COLORES.rojo, COLORES.rojoFondo],
  neutro: gris,
};

export const colorEstado = (codigo) => COLOR_ESTADO[codigo] || gris;
export const colorValidacion = (codigo) => COLOR_VALIDACION[codigo] || gris;
export const colorPlazo = (clase) => COLOR_PLAZO[clase] || gris;
/** Columna «Puntaje» de la bandeja de validación de la web (compromiso.puntua, ev4-4.1.0). null si el servidor no lo trae. */
export function insigniaPuntaje(puntua) {
  if (puntua === true) return { texto: 'Suma', colores: [COLORES.verde, COLORES.verdeFondo] };
  if (puntua === false) return { texto: 'No suma', colores: gris };
  return null;
}
export const colorSemaforo = (color) => COLOR_SEMAFORO[color] || gris;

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

/** 72.5 → "72,5 %", 80 → "80 %" (coma decimal, como la web). */
export function porcentaje(valor) {
  if (valor === null || valor === undefined || Number.isNaN(Number(valor))) return '—';
  const n = Math.round(Number(valor) * 10) / 10;
  return `${String(n).replace('.', ',')} %`;
}

export function plural(n, singular, varios) {
  return `${n} ${n === 1 ? singular : varios}`;
}

/** Primer nombre para el saludo: "Bruno Castillo Peña" → "Bruno". */
export function primerNombre(nombre) {
  return String(nombre || '').trim().split(/\s+/)[0] || '';
}
