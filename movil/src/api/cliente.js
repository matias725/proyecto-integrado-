/**
 * Cliente de la API REST del SGR (/api/v1/).
 *
 * Referencia de cada llamada: docs/movil/notas_app_movil.md (secciones 3 y 4).
 * - Token en el almacén seguro del teléfono (src/api/almacen.js), nunca la contraseña.
 * - Todas las respuestas de error del servidor tienen la forma {"error": "...", "codigo": "..."}:
 *   se lanzan como ErrorApi con el mensaje del servidor (ya viene en español y pensado para la persona).
 * - Sin red o con el laboratorio apagado la conexión queda esperando: se corta a los `segundos` con el
 *   código propio `sin_conexion`.
 */
import * as almacen from './almacen';
import { parteArchivo } from './archivo';

export const SERVIDOR_POR_DEFECTO =
  process.env.EXPO_PUBLIC_SGR_API || 'https://3.211.71.204/api/v1';

const CLAVE_TOKEN = 'sgr_token';
const CLAVE_SERVIDOR = 'sgr_servidor';

export class ErrorApi extends Error {
  constructor(mensaje, codigo, http = null, campos = null) {
    super(mensaje);
    this.name = 'ErrorApi';
    this.codigo = codigo;
    this.http = http;
    this.campos = campos;
  }
}

// --- Configuración guardada en el teléfono ---------------------------------
let servidorEnMemoria = null;

/** Quita espacios y barras finales; agrega /api/v1 si la persona escribió solo la dirección del sitio. */
export function normalizarServidor(texto) {
  let s = String(texto || '').trim().replace(/\/+$/, '');
  if (!s) return SERVIDOR_POR_DEFECTO;
  if (!/^https?:\/\//i.test(s)) s = `https://${s}`;
  if (!/\/api\/v\d+$/i.test(s)) s = `${s}/api/v1`;
  return s;
}

export async function servidor() {
  if (servidorEnMemoria) return servidorEnMemoria;
  const guardado = await almacen.leer(CLAVE_SERVIDOR);
  servidorEnMemoria = guardado || SERVIDOR_POR_DEFECTO;
  return servidorEnMemoria;
}

/**
 * Cambia el servidor («Opciones del servidor»). En la app instalada solo se aceptan direcciones https://, para que nadie
 * pueda apuntar el teléfono a un servidor sin cifrar y leer contraseñas; http:// queda solo para desarrollo local.
 */
export async function cambiarServidor(texto, { permitirHttp = __DEV__ } = {}) {
  const s = normalizarServidor(texto);
  if (!permitirHttp && !/^https:\/\//i.test(s)) {
    throw new ErrorApi('Por seguridad, la dirección del servidor debe empezar con https://', 'servidor_inseguro', 400);
  }
  servidorEnMemoria = s;
  if (s === SERVIDOR_POR_DEFECTO) await almacen.borrar(CLAVE_SERVIDOR);
  else await almacen.guardar(CLAVE_SERVIDOR, s);
  return s;
}

/** Dirección de una página de la web del SGR en el mismo servidor de la API (sin /api/v1). */
export async function direccionWeb(ruta = '/') {
  const base = (await servidor()).replace(/\/api\/v\d+$/i, '');
  return `${base}${ruta}`;
}

export async function token() {
  return almacen.leer(CLAVE_TOKEN);
}

export async function borrarToken() {
  await almacen.borrar(CLAVE_TOKEN);
}

/** Solo para pruebas: olvida el servidor que quedó en memoria. */
export function _reiniciar() {
  servidorEnMemoria = null;
}

// --- Llamada genérica -----------------------------------------------------
export function armarConsulta(parametros = {}) {
  const partes = Object.entries(parametros)
    .filter(([, v]) => v !== undefined && v !== null && v !== '' && v !== false)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v === true ? '1' : v)}`);
  return partes.length ? `?${partes.join('&')}` : '';
}

export async function llamar(ruta, { metodo = 'GET', json, formulario, segundos = 20, conToken = true } = {}) {
  const cabeceras = { Accept: 'application/json' };
  if (conToken) {
    const t = await token();
    if (t) cabeceras.Authorization = `Bearer ${t}`;
  }
  let cuerpo;
  if (json !== undefined) {
    cabeceras['Content-Type'] = 'application/json';
    cuerpo = JSON.stringify(json);
  }
  if (formulario) cuerpo = formulario; // FormData: el Content-Type (con su boundary) lo pone fetch

  const base = await servidor();
  const control = new AbortController();
  const reloj = setTimeout(() => control.abort(), segundos * 1000);
  let r;
  try {
    r = await fetch(`${base}${ruta}`, { method: metodo, headers: cabeceras, body: cuerpo, signal: control.signal });
  } catch {
    throw new ErrorApi(
      'No se pudo conectar con el servidor. Revisa tu conexión o si el laboratorio está encendido.',
      'sin_conexion',
    );
  } finally {
    clearTimeout(reloj);
  }

  if (r.status === 204) return null;
  let datos;
  try {
    datos = await r.json();
  } catch {
    datos = null;
  }
  if (!r.ok) {
    if (r.status === 401 && conToken) await borrarToken();
    if (r.status === 502 || r.status === 503) {
      throw new ErrorApi('El servidor se está reiniciando. Intenta de nuevo en unos segundos.', 'reiniciando', r.status);
    }
    const mensaje = (datos && datos.error) || `El servidor respondió con un error (${r.status}).`;
    throw new ErrorApi(mensaje, (datos && datos.codigo) || 'http', r.status, (datos && datos.errores) || null);
  }
  if (datos === null) throw new ErrorApi('Respuesta inesperada del servidor.', 'respuesta', r.status);
  return datos;
}

// --- Llamadas de la API (sección 4 del instructivo) -------------------------
export async function probarConexion() {
  return llamar('/', { conToken: false, segundos: 10 });
}

export async function iniciarSesion(usuario, clave, dispositivo = 'App SGR') {
  const u = String(usuario || '').trim();
  if (!u || !clave) throw new ErrorApi('Escribe tu usuario (o correo) y tu contraseña.', 'campos', 400);
  const datos = await llamar('/sesion/', { metodo: 'POST', json: { usuario: u, clave, dispositivo }, conToken: false });
  await almacen.guardar(CLAVE_TOKEN, datos.token);
  return datos.usuario;
}

/** Invalida el token en el servidor y lo borra del teléfono aunque el servidor no responda. */
export async function cerrarSesion() {
  try {
    if (await token()) await llamar('/sesion/', { metodo: 'DELETE', segundos: 8 });
  } catch {
    // sin conexión o token ya vencido: igual se borra del teléfono
  } finally {
    await borrarToken();
  }
}

export const yo = () => llamar('/yo/');
export const resumen = () => llamar('/resumen/');
export const compromisos = (filtros = {}) => llamar(`/compromisos/${armarConsulta(filtros)}`);
export const compromiso = (id) => llamar(`/compromisos/${id}/`);
export const aprobaciones = (filtros = {}) => llamar(`/aprobaciones/${armarConsulta(filtros)}`);

export function moverEstado(id, estado, observacion = '') {
  return llamar(`/compromisos/${id}/estado/`, { metodo: 'POST', json: { estado, observacion } });
}

export function aprobar(id) {
  return llamar(`/compromisos/${id}/aprobacion/`, { metodo: 'POST', json: { decision: 'aprobar' } });
}

export function rechazar(id, motivo) {
  const m = String(motivo || '').trim();
  if (m.length < 5) {
    return Promise.reject(new ErrorApi('Escribe el motivo del rechazo (al menos 5 caracteres).', 'motivo', 400));
  }
  return llamar(`/compromisos/${id}/aprobacion/`, { metodo: 'POST', json: { decision: 'rechazar', motivo: m } });
}

/** Sube una foto ya reducida ({uri, nombre, tipo}) como evidencia del compromiso. */
export async function subirEvidencia(id, foto, descripcion = '') {
  const formulario = new FormData();
  const parte = await parteArchivo(foto);
  if (parte.nombre) formulario.append('archivo', parte.valor, parte.nombre);
  else formulario.append('archivo', parte.valor);
  formulario.append('descripcion', String(descripcion || '').slice(0, 200));
  return llamar(`/compromisos/${id}/evidencias/`, { metodo: 'POST', formulario, segundos: 60 });
}
