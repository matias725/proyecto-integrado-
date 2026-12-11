/**
 * Servidor falso para las pruebas de la app: reemplaza `fetch` y responde según método y ruta,
 * con la misma forma de JSON que la API real (docs/movil/notas_app_movil.md).
 */
export const BASE = 'https://3.211.71.204/api/v1';

export function respuesta(status, cuerpo) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (cuerpo === undefined) throw new SyntaxError('sin cuerpo');
      return cuerpo;
    },
  };
}

export const error = (status, codigo, mensaje) => respuesta(status, { error: mensaje, codigo });

/**
 * rutas: { 'GET /resumen/': (pedido) => respuesta(...) | objeto, ... }
 * Un objeto plano se responde con 200. Devuelve la lista de pedidos recibidos.
 */
export function instalarServidor(rutas) {
  const pedidos = [];
  global.fetch = jest.fn(async (url, opciones = {}) => {
    const metodo = opciones.method || 'GET';
    const u = new URL(url);
    const ruta = u.pathname.replace(/^\/api\/v1/, '');
    const pedido = {
      url,
      metodo,
      ruta,
      consulta: Object.fromEntries(u.searchParams.entries()),
      cabeceras: opciones.headers || {},
      cuerpo: opciones.body,
      json: typeof opciones.body === 'string' ? JSON.parse(opciones.body) : null,
    };
    pedidos.push(pedido);
    const clave = `${metodo} ${ruta}`;
    const manejador = rutas[clave];
    if (!manejador) return error(404, 'no_encontrado', `Ruta no simulada: ${clave}`);
    const r = typeof manejador === 'function' ? await manejador(pedido) : manejador;
    return r && typeof r.status === 'number' && typeof r.json === 'function' ? r : respuesta(200, r);
  });
  pedidos.de = (metodo, ruta) => pedidos.filter((p) => p.metodo === metodo && p.ruta === ruta);
  return pedidos;
}

// ---------------------------------------------------------------------------
// Datos ficticios con la forma de la API
// ---------------------------------------------------------------------------
export const funcionario = {
  id: 4,
  nombre: 'Bruno Castillo Peña',
  usuario: 'bcastillo',
  rol: { codigo: 'ROL04', nombre: 'Funcionario' },
  cargo: 'Gestor social',
  delegaciones: [{ codigo: 'DEL06', nombre: 'Delegación Rural' }],
  puede: { ver_compromisos: true, subir_evidencias: true, mover_compromisos: true, aprobar: false },
};

export const coordinadora = {
  id: 2,
  nombre: 'Elena Muñoz Tapia',
  usuario: 'emunoz',
  rol: { codigo: 'ROL02', nombre: 'Coordinación' },
  cargo: 'Coordinadora territorial',
  delegaciones: [
    { codigo: 'DEL01', nombre: 'Delegación Centro' },
    { codigo: 'DEL06', nombre: 'Delegación Rural' },
  ],
  puede: { ver_compromisos: true, subir_evidencias: false, mover_compromisos: false, aprobar: true },
};

export const periodo = { id: 3, nombre: 'Trimestre 2026-Q4', inicio: '2026-10-01', termino: '2026-12-31', abierto: true };

export function compromisoLista(extra = {}) {
  return {
    id: 1234,
    folio: 'AC-2026-001234',
    titulo: 'Retiro de escombros en pasaje Los Olivos',
    estado: 'EN_PROCESO',
    estado_nombre: 'En proceso',
    fecha: '2026-11-28',
    fecha_compromiso: '2026-12-05',
    vencida: true,
    plazo: { texto: 'Vencida · 4 días de atraso', clase: 'vencido' },
    validacion: 'PENDIENTE',
    validacion_nombre: 'Por validar',
    puntua: true,
    motivo_rechazo: null,
    corregida: false,
    responsable: { id: 4, nombre: 'Bruno Castillo Peña' },
    delegacion: { codigo: 'DEL06', nombre: 'Delegación Rural' },
    item: { codigo: 'IT020', nombre: 'Atención de requerimiento de usuario' },
    lugar: 'Las Rojas · pasaje Los Olivos',
    organizacion: 'Junta de Vecinos Las Rojas',
    total_evidencias: 0,
    url_web: 'https://3.211.71.204/actividades/1234/',
    ...extra,
  };
}

export function compromisoDetalle(extra = {}, permisos = {}) {
  return {
    ...compromisoLista(),
    descripcion: 'La vecina pide retirar escombros que bloquean el pasaje.',
    area_apoyo: 'DISERCO',
    origen: 'Externa (en terreno)',
    fecha_cierre: null,
    periodo,
    validada_por: null,
    validada_en: null,
    evidencias: [],
    historial: [
      { fecha: '2026-11-29T10:00:00+00:00', usuario: 'Bruno Castillo Peña', estado_anterior: 'PENDIENTE', estado_nuevo: 'EN_PROCESO', observacion: 'Se coordinó con la cuadrilla' },
    ],
    permisos: { subir_evidencia: true, aprobar: false, mover: true, estados_posibles: ['INGRESADO', 'PENDIENTE', 'VENCIDO', 'REALIZADO'], ...permisos },
    ...extra,
  };
}

export const evidencia = {
  id: 77,
  nombre: 'evidencia.jpg',
  descripcion: 'Pasaje despejado',
  tipo: 'image/jpeg',
  es_imagen: true,
  tamano: 512000,
  subida_por: 'Bruno Castillo Peña',
  subida_en: '2026-12-10T11:52:03+00:00',
  url: 'https://3.211.71.204/api/v1/evidencias/77/archivo',
};

export function pagina(resultados, extra = {}) {
  return { total: resultados.length, pagina: 1, paginas: 1, por_pagina: 20, periodo, resultados, ...extra };
}

/** «Mi cumplimiento» del resumen (ev4-4.1.0), con la forma exacta de la API; `equipo` para delegado o coordinación. */
export function cumplimientoDe(extra = {}) {
  return {
    porcentaje: 72.5,
    color: 'ambar',
    sin_metas: false,
    bajo_minimo: true,
    minimo: 80,
    tope: 120,
    esperado_al_dia: 78.3,
    dia: 72,
    dias: 92,
    equipo: null,
    ...extra,
  };
}

export const equipoDe = (extra = {}) => ({ promedio: 65.1, color: 'ambar', integrantes: 5, bajo_minimo: 2, delegacion: null, ...extra });

export function resumenDe(extra = {}) {
  return {
    periodo,
    compromisos: { total: 29, por_estado: { INGRESADO: 3, PENDIENTE: 4, EN_PROCESO: 5, VENCIDO: 6, REALIZADO: 11 }, vencidas: 9, sin_evidencia: 17, rechazadas: 1 },
    por_aprobar: null,
    cumplimiento: cumplimientoDe(),
    ...extra,
  };
}

/** Deja un token guardado, como si la persona ya hubiera iniciado sesión antes. */
export function conTokenGuardado(t = 'sgr_prueba') {
  require('expo-secure-store').__datos.set('sgr_token', t);
}

export function limpiarAlmacen() {
  require('expo-secure-store').__datos.clear();
}
