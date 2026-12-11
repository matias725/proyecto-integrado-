/**
 * Integración: el mismo cliente que usa la app (src/api/cliente.js) contra la API real de Django.
 * Recorre el guion de la demostración EV4 y los errores que la app debe saber mostrar.
 *
 * Ejecutar con: bash scripts/probar_contra_api.sh   (levanta Django local con datos de demostración)
 */
import fs from 'fs';
import os from 'os';
import path from 'path';

import * as api from '../../src/api/cliente';

const BASE = process.env.SGR_API_PRUEBAS || 'http://127.0.0.1:8000/api/v1';
// La define scripts/probar_contra_api.sh (al azar en cada ejecución); nunca se escribe en el repositorio
const CLAVE = process.env.SGR_CLAVE_PRUEBAS;
if (!CLAVE) throw new Error('Falta SGR_CLAVE_PRUEBAS (la define scripts/probar_contra_api.sh)');
const FOTO = path.join(__dirname, '../../pruebas-utiles/evidencia_prueba.jpg');

async function entrarComo(usuario) {
  await api.cerrarSesion();
  return api.iniciarSesion(usuario, CLAVE, 'Pruebas de integración');
}

/** Busca entre los compromisos del funcionario uno en que pueda subir foto y marcarlo realizado. */
async function compromisoUtilizable(excluir = []) {
  for (let pagina = 1; pagina <= 5; pagina += 1) {
    const lista = await api.compromisos({ pagina, por_pagina: 50 });
    for (const c of lista.resultados) {
      if (excluir.includes(c.id) || c.estado === 'REALIZADO' || c.validacion !== 'PENDIENTE') continue;
      const d = await api.compromiso(c.id);
      if (d.permisos.subir_evidencia && d.permisos.estados_posibles.includes('REALIZADO')) return d;
    }
    if (pagina >= lista.paginas) break;
  }
  throw new Error('No hay compromisos de bcastillo disponibles para la prueba (¿datos de demostración cargados?)');
}

const foto = () => ({ uri: `file://${FOTO}`, nombre: 'evidencia.jpg', tipo: 'image/jpeg' });

let compromisoA; // se sube foto, se marca realizado y se aprueba
let compromisoB; // se rechaza y se corrige

beforeAll(async () => {
  await api.cambiarServidor(BASE);
});

afterAll(async () => {
  await api.cerrarSesion();
});

test('prueba de conexión sin sesión (GET /)', async () => {
  const r = await api.probarConexion();
  expect(r.version).toBe(1);
  expect(r.sistema).toMatch(/^ev4/);
});

test('contraseña incorrecta: 401 credenciales con mensaje para la persona', async () => {
  await expect(api.iniciarSesion('bcastillo', 'no-es-la-clave')).rejects.toMatchObject({ http: 401, codigo: 'credenciales' });
  expect(await api.token()).toBeNull();
});

test('sin token: 401 token_invalido', async () => {
  await expect(api.resumen()).rejects.toMatchObject({ http: 401, codigo: 'token_invalido' });
});

test('funcionario: inicia sesión, ve su perfil y su resumen', async () => {
  const u = await entrarComo('bcastillo');
  expect(u.usuario).toBe('bcastillo');
  expect(u.puede).toMatchObject({ subir_evidencias: true, aprobar: false });
  expect(await api.token()).toMatch(/^sgr_/);
  const yo = await api.yo();
  expect(yo.usuario.id).toBe(u.id);
  const r = await api.resumen();
  expect(r.compromisos.total).toBeGreaterThan(0);
  expect(r.por_aprobar).toBeNull();
  // S-1 (servidor ev4-4.1.0): «Mi cumplimiento» del tablero de la web
  expect(typeof r.cumplimiento.minimo).toBe('number');
  expect(typeof r.cumplimiento.tope).toBe('number');
  expect(['verde', 'ambar', 'rojo', 'neutro']).toContain(r.cumplimiento.color);
});

test('funcionario: la lista trae solo sus compromisos y acepta filtros', async () => {
  const lista = await api.compromisos({ por_pagina: 50 });
  expect(lista.resultados.length).toBeGreaterThan(0);
  expect(new Set(lista.resultados.map((c) => c.responsable.usuario || c.responsable.nombre))).toEqual(new Set(['Bruno Castillo Peña']));
  const vencidas = await api.compromisos({ plazo: 'vencidas', por_pagina: 50 });
  expect(vencidas.resultados.every((c) => c.vencida)).toBe(true);
  const realizados = await api.compromisos({ estado: 'REALIZADO', por_pagina: 50 });
  expect(realizados.resultados.every((c) => c.estado === 'REALIZADO')).toBe(true);
  const primero = lista.resultados[0];
  const porFolio = await api.compromisos({ q: primero.folio });
  expect(porFolio.resultados.map((c) => c.id)).toContain(primero.id);
  // S-2 (ev4-4.1.0): cada compromiso dice si suma puntaje
  expect(lista.resultados.every((c) => typeof c.puntua === 'boolean')).toBe(true);
  // S-3 (ev4-4.1.0): evidencia=sin trae los abiertos sin foto, el mismo número que «Sin foto» del resumen
  const resumen = await api.resumen();
  const sinFoto = await api.compromisos({ evidencia: 'sin', por_pagina: 50 });
  expect(sinFoto.total).toBe(resumen.compromisos.sin_evidencia);
  expect(sinFoto.resultados.every((c) => c.total_evidencias === 0 && c.estado !== 'REALIZADO')).toBe(true);
});

test('funcionario: sube una foto real como evidencia (multipart, como el teléfono)', async () => {
  compromisoA = await compromisoUtilizable();
  const antes = compromisoA.evidencias.length;
  const r = await api.subirEvidencia(compromisoA.id, foto(), 'Pasaje despejado (prueba de integración)');
  expect(r.mensaje).toMatch(/Evidencia adjuntada/);
  expect(r.evidencia.es_imagen).toBe(true);
  const d = await api.compromiso(compromisoA.id);
  expect(d.evidencias).toHaveLength(antes + 1);
  expect(d.evidencias.at(-1).descripcion).toBe('Pasaje despejado (prueba de integración)');
});

test('la foto subida se descarga solo con el token', async () => {
  const d = await api.compromiso(compromisoA.id);
  const url = d.evidencias.at(-1).url;
  const sinToken = await fetch(url);
  expect(sinToken.status).toBe(401);
  const conToken = await fetch(url, { headers: { Authorization: `Bearer ${await api.token()}` } });
  expect(conToken.status).toBe(200);
  expect(conToken.headers.get('content-type')).toMatch(/image\/jpeg/);
  expect(Buffer.from(await conToken.arrayBuffer()).equals(fs.readFileSync(FOTO))).toBe(true);
});

test('archivo que no es imagen aunque se llame .jpg: 400 archivo_invalido', async () => {
  const falso = path.join(os.tmpdir(), 'no-es-foto.jpg');
  fs.writeFileSync(falso, 'esto es texto, no una foto');
  await expect(api.subirEvidencia(compromisoA.id, { uri: `file://${falso}`, nombre: 'no-es-foto.jpg', tipo: 'image/jpeg' })).rejects.toMatchObject({
    http: 400,
    codigo: 'archivo_invalido',
  });
});

test('foto de más de 2 MB sin reducir: 400 archivo_invalido (por eso la app la reduce)', async () => {
  const grande = path.join(os.tmpdir(), 'grande.jpg');
  fs.writeFileSync(grande, Buffer.concat([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), Buffer.alloc(2.2 * 1024 * 1024)]));
  await expect(api.subirEvidencia(compromisoA.id, { uri: `file://${grande}`, nombre: 'grande.jpg', tipo: 'image/jpeg' })).rejects.toMatchObject({
    http: 400,
    codigo: 'archivo_invalido',
  });
});

test('funcionario: marca realizado; repetirlo responde 409 mismo_estado', async () => {
  await api.moverEstado(compromisoA.id, 'REALIZADO', 'Escombros retirados (prueba)');
  const d = await api.compromiso(compromisoA.id);
  expect(d.estado).toBe('REALIZADO');
  expect(d.fecha_cierre).not.toBeNull();
  expect(d.historial.some((h) => h.estado_nuevo === 'REALIZADO' && h.observacion === 'Escombros retirados (prueba)')).toBe(true);
  await expect(api.moverEstado(compromisoA.id, 'REALIZADO')).rejects.toMatchObject({ http: 409, codigo: 'mismo_estado' });
});

test('funcionario no puede aprobar: 403', async () => {
  await expect(api.aprobar(compromisoA.id)).rejects.toMatchObject({ http: 403 });
  await expect(api.aprobaciones()).rejects.toMatchObject({ http: 403, codigo: 'sin_permiso' });
});

test('otra funcionaria no ve el compromiso de Bruno: 404 no_encontrado', async () => {
  await entrarComo('cvega');
  await expect(api.compromiso(compromisoA.id)).rejects.toMatchObject({ http: 404, codigo: 'no_encontrado' });
});

test('coordinadora: el compromiso con foto aparece en «Validación» y lo aprueba', async () => {
  const u = await entrarComo('emunoz');
  expect(u.puede.aprobar).toBe(true);
  const r = await api.resumen();
  expect(r.por_aprobar).toBeGreaterThan(0);
  // la coordinadora no tiene metas propias: ve el resultado del equipo
  expect(r.cumplimiento.sin_metas).toBe(true);
  expect(r.cumplimiento.porcentaje).toBeNull();
  const bandeja = await api.aprobaciones({ por_pagina: 50 });
  expect(bandeja.resultados.map((c) => c.id)).toContain(compromisoA.id);
  expect(bandeja.resultados.every((c) => c.total_evidencias > 0)).toBe(true);
  const d = await api.compromiso(compromisoA.id);
  expect(d.permisos.aprobar).toBe(true);
  const aprobado = await api.aprobar(compromisoA.id);
  expect(aprobado.validacion).toBe('VALIDADA');
  expect(aprobado.validada_por).toBe(u.nombre);
});

test('aprobar dos veces (doble toque): 409 ya_decidido', async () => {
  await expect(api.aprobar(compromisoA.id)).rejects.toMatchObject({ http: 409, codigo: 'ya_decidido' });
});

test('rechazo con motivo, corrección del funcionario y vuelta a la bandeja como «corregido»', async () => {
  await entrarComo('bcastillo');
  compromisoB = await compromisoUtilizable([compromisoA.id]);
  await api.subirEvidencia(compromisoB.id, foto(), 'Primera foto');

  await entrarComo('emunoz');
  await expect(api.rechazar(compromisoB.id, 'no')).rejects.toMatchObject({ codigo: 'motivo' });
  const rechazado = await api.rechazar(compromisoB.id, 'La foto no muestra el lugar del compromiso');
  expect(rechazado.validacion).toBe('RECHAZADA');

  await entrarComo('bcastillo');
  const visto = await api.compromiso(compromisoB.id);
  expect(visto.validacion).toBe('RECHAZADA');
  expect(visto.motivo_rechazo).toBe('La foto no muestra el lugar del compromiso');
  const correccion = await api.subirEvidencia(compromisoB.id, foto(), 'Foto corregida');
  expect(correccion.volvio_a_revision).toBe(true);

  await entrarComo('emunoz');
  const bandeja = await api.aprobaciones({ por_pagina: 50 });
  const enBandeja = bandeja.resultados.find((c) => c.id === compromisoB.id);
  expect(enBandeja).toMatchObject({ corregida: true, motivo_rechazo: 'La foto no muestra el lugar del compromiso' });
  expect((await api.aprobar(compromisoB.id)).validacion).toBe('VALIDADA');
});

test('consultor (solo lectura): no aprueba', async () => {
  const u = await entrarComo('lectura');
  expect(u.puede.aprobar).toBe(false);
  await expect(api.aprobaciones()).rejects.toMatchObject({ http: 403 });
});

test('cerrar sesión invalida el token en el servidor', async () => {
  await entrarComo('bcastillo');
  const t = await api.token();
  await api.cerrarSesion();
  expect(await api.token()).toBeNull();
  const r = await fetch(`${BASE}/yo/`, { headers: { Authorization: `Bearer ${t}` } });
  expect(r.status).toBe(401);
});
