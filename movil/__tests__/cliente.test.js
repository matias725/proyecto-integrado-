/**
 * Pruebas del cliente de la API (src/api/cliente.js): sesión, cabeceras, errores del servidor,
 * sin conexión, tiempo agotado y subida de fotos.
 */
import * as SecureStore from 'expo-secure-store';

import * as api from '../src/api/cliente';
import { BASE, conTokenGuardado, error, funcionario, instalarServidor, limpiarAlmacen, respuesta } from '../pruebas-utiles/servidorFalso';

beforeEach(() => {
  limpiarAlmacen();
  api._reiniciar();
  jest.clearAllMocks();
});

describe('dirección del servidor', () => {
  test.each([
    ['', 'https://3.211.71.204/api/v1'],
    ['  https://3.211.71.204/api/v1/  ', 'https://3.211.71.204/api/v1'],
    ['3.211.71.204', 'https://3.211.71.204/api/v1'],
    ['https://otra.cl', 'https://otra.cl/api/v1'],
    ['http://192.168.1.10:8000/', 'http://192.168.1.10:8000/api/v1'],
  ])('normaliza «%s»', (entrada, esperado) => {
    expect(api.normalizarServidor(entrada)).toBe(esperado);
  });

  test('por defecto usa la API publicada en AWS con HTTPS', async () => {
    expect(await api.servidor()).toBe(BASE);
    expect(BASE.startsWith('https://')).toBe(true);
  });

  test('cambiarServidor guarda la dirección y las llamadas la usan', async () => {
    const pedidos = instalarServidor({ 'GET /': { api: 'SGR', version: 1, sistema: 'ev4-4.1.0' } });
    await api.cambiarServidor('10.0.2.2:8000');
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith('sgr_servidor', 'https://10.0.2.2:8000/api/v1');
    await api.probarConexion();
    expect(pedidos[0].url).toBe('https://10.0.2.2:8000/api/v1/');
  });

  test('en la app instalada solo acepta https:// (R-13)', async () => {
    await expect(api.cambiarServidor('http://10.0.0.5:8000', { permitirHttp: false })).rejects.toMatchObject({ codigo: 'servidor_inseguro' });
    expect(SecureStore.setItemAsync).not.toHaveBeenCalled();
    expect(await api.servidor()).toBe(BASE);
    await expect(api.cambiarServidor('3.211.71.205', { permitirHttp: false })).resolves.toBe('https://3.211.71.205/api/v1');
  });

  test('volver a la dirección por defecto borra la guardada', async () => {
    await api.cambiarServidor('');
    expect(SecureStore.deleteItemAsync).toHaveBeenCalledWith('sgr_servidor');
  });
});

test('direccionWeb arma páginas de la web en el mismo servidor', async () => {
  expect(await api.direccionWeb('/recuperar/')).toBe('https://3.211.71.204/recuperar/');
  await api.cambiarServidor('http://10.0.2.2:8000');
  expect(await api.direccionWeb('/recuperar/')).toBe('http://10.0.2.2:8000/recuperar/');
});

describe('armarConsulta', () => {
  test('omite vacíos y codifica', () => {
    expect(api.armarConsulta({ estado: 'VENCIDO', q: 'Los Olivos', plazo: '', mios: undefined, todas: true, x: null })).toBe(
      '?estado=VENCIDO&q=Los%20Olivos&todas=1',
    );
    expect(api.armarConsulta({})).toBe('');
  });
});

describe('inicio de sesión', () => {
  test('envía usuario, clave y dispositivo; guarda solo el token', async () => {
    const pedidos = instalarServidor({
      'POST /sesion/': { token: 'sgr_abc', tipo: 'Bearer', vence: '2026-12-18T00:00:00+00:00', usuario: funcionario },
    });
    const u = await api.iniciarSesion('  bcastillo ', 'clave-secreta', 'App SGR · Android');
    expect(u.nombre).toBe('Bruno Castillo Peña');
    expect(pedidos[0].json).toEqual({ usuario: 'bcastillo', clave: 'clave-secreta', dispositivo: 'App SGR · Android' });
    expect(pedidos[0].cabeceras.Authorization).toBeUndefined();
    expect(pedidos[0].cabeceras['Content-Type']).toBe('application/json');
    expect(SecureStore.setItemAsync).toHaveBeenCalledTimes(1);
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith('sgr_token', 'sgr_abc');
    // la contraseña nunca se guarda en el teléfono
    expect(JSON.stringify(SecureStore.setItemAsync.mock.calls)).not.toContain('clave-secreta');
  });

  test('sin usuario o sin clave no llama al servidor', async () => {
    instalarServidor({});
    await expect(api.iniciarSesion('', 'x')).rejects.toMatchObject({ codigo: 'campos' });
    await expect(api.iniciarSesion('bcastillo', '')).rejects.toMatchObject({ codigo: 'campos' });
    expect(global.fetch).not.toHaveBeenCalled();
  });

  test.each([
    [401, 'credenciales', 'Usuario, correo o contraseña incorrectos.'],
    [423, 'bloqueada', 'Cuenta bloqueada por 10 minutos.'],
    [403, 'inactiva', 'La cuenta está desactivada.'],
    [429, 'limite', 'Demasiados intentos desde esta conexión.'],
  ])('HTTP %i (%s): entrega el mensaje del servidor', async (status, codigo, mensaje) => {
    instalarServidor({ 'POST /sesion/': error(status, codigo, mensaje) });
    await expect(api.iniciarSesion('bcastillo', 'mala')).rejects.toMatchObject({ message: mensaje, codigo, http: status });
    expect(await api.token()).toBeNull();
  });
});

describe('llamadas con sesión', () => {
  test('envían el token en la cabecera Authorization', async () => {
    conTokenGuardado('sgr_xyz');
    const pedidos = instalarServidor({ 'GET /resumen/': { compromisos: {} } });
    await api.resumen();
    expect(pedidos[0].cabeceras.Authorization).toBe('Bearer sgr_xyz');
  });

  test('401 token_invalido borra el token guardado', async () => {
    conTokenGuardado();
    instalarServidor({ 'GET /yo/': error(401, 'token_invalido', 'Su sesión no es válida o ya venció.') });
    await expect(api.yo()).rejects.toMatchObject({ http: 401, codigo: 'token_invalido' });
    expect(await api.token()).toBeNull();
  });

  test('un 403 no borra el token', async () => {
    conTokenGuardado();
    instalarServidor({ 'GET /aprobaciones/': error(403, 'sin_permiso', 'Su perfil no permite aprobar.') });
    await expect(api.aprobaciones()).rejects.toMatchObject({ codigo: 'sin_permiso' });
    expect(await api.token()).toBe('sgr_prueba');
  });

  test('filtros de la lista van en la URL', async () => {
    conTokenGuardado();
    const pedidos = instalarServidor({ 'GET /compromisos/': { resultados: [] } });
    await api.compromisos({ estado: 'VENCIDO', plazo: 'vencidas', q: 'AC-2026-000123', pagina: 2, por_pagina: 20 });
    expect(pedidos[0].consulta).toEqual({ estado: 'VENCIDO', plazo: 'vencidas', q: 'AC-2026-000123', pagina: '2', por_pagina: '20' });
  });

  test('sin red: error propio sin_conexion con mensaje claro', async () => {
    global.fetch = jest.fn(async () => {
      throw new TypeError('Network request failed');
    });
    await expect(api.resumen()).rejects.toMatchObject({ codigo: 'sin_conexion', message: expect.stringMatching(/laboratorio/) });
  });

  test('servidor que no responde: se corta a los segundos indicados', async () => {
    jest.useFakeTimers();
    global.fetch = jest.fn(
      (url, { signal }) =>
        new Promise((_, rechazar) => {
          signal.addEventListener('abort', () => rechazar(new Error('aborted')));
        }),
    );
    const promesa = api.llamar('/resumen/', { segundos: 20 });
    const verificacion = expect(promesa).rejects.toMatchObject({ codigo: 'sin_conexion' });
    await jest.advanceTimersByTimeAsync(20000);
    await verificacion;
    jest.useRealTimers();
  });

  test('502 durante una actualización: mensaje de reintentar', async () => {
    global.fetch = jest.fn(async () => respuesta(502, undefined));
    await expect(api.resumen()).rejects.toMatchObject({ codigo: 'reiniciando', http: 502 });
  });

  test('error 500 sin JSON: mensaje genérico con el código HTTP', async () => {
    global.fetch = jest.fn(async () => respuesta(500, undefined));
    await expect(api.resumen()).rejects.toMatchObject({ message: expect.stringContaining('500'), http: 500 });
  });

  test('204 sin contenido devuelve null', async () => {
    conTokenGuardado();
    instalarServidor({ 'DELETE /sesion/': respuesta(204, undefined) });
    await expect(api.llamar('/sesion/', { metodo: 'DELETE' })).resolves.toBeNull();
  });
});

describe('cerrar sesión', () => {
  test('invalida el token en el servidor y lo borra del teléfono', async () => {
    conTokenGuardado('sgr_t');
    const pedidos = instalarServidor({ 'DELETE /sesion/': respuesta(204, undefined) });
    await api.cerrarSesion();
    expect(pedidos.de('DELETE', '/sesion/')).toHaveLength(1);
    expect(pedidos[0].cabeceras.Authorization).toBe('Bearer sgr_t');
    expect(await api.token()).toBeNull();
  });

  test('sin conexión igual borra el token del teléfono', async () => {
    conTokenGuardado();
    global.fetch = jest.fn(async () => {
      throw new TypeError('Network request failed');
    });
    await api.cerrarSesion();
    expect(await api.token()).toBeNull();
  });
});

describe('acciones sobre un compromiso', () => {
  beforeEach(() => conTokenGuardado());

  test('mover en el TUBO', async () => {
    const pedidos = instalarServidor({ 'POST /compromisos/9/estado/': { id: 9, estado: 'REALIZADO' } });
    await api.moverEstado(9, 'REALIZADO', 'Escombros retirados');
    expect(pedidos[0].json).toEqual({ estado: 'REALIZADO', observacion: 'Escombros retirados' });
  });

  test('aprobar', async () => {
    const pedidos = instalarServidor({ 'POST /compromisos/9/aprobacion/': { validacion: 'VALIDADA' } });
    await api.aprobar(9);
    expect(pedidos[0].json).toEqual({ decision: 'aprobar' });
  });

  test('rechazar exige motivo de al menos 5 caracteres antes de llamar', async () => {
    instalarServidor({});
    await expect(api.rechazar(9, '  no ')).rejects.toMatchObject({ codigo: 'motivo' });
    expect(global.fetch).not.toHaveBeenCalled();
  });

  test('rechazar con motivo', async () => {
    const pedidos = instalarServidor({ 'POST /compromisos/9/aprobacion/': { validacion: 'RECHAZADA' } });
    await api.rechazar(9, '  La foto no muestra el pasaje ');
    expect(pedidos[0].json).toEqual({ decision: 'rechazar', motivo: 'La foto no muestra el pasaje' });
  });

  test('subir evidencia: multipart sin Content-Type manual y con 60 s de espera', async () => {
    const pedidos = instalarServidor({
      'POST /compromisos/9/evidencias/': respuesta(201, { mensaje: 'Evidencia adjuntada.', volvio_a_revision: false }),
    });
    const espera = jest.spyOn(global, 'setTimeout');
    const r = await api.subirEvidencia(9, { uri: 'file:///f.jpg', nombre: 'evidencia.jpg', tipo: 'image/jpeg' }, 'x'.repeat(250));
    expect(r.mensaje).toBe('Evidencia adjuntada.');
    const p = pedidos[0];
    expect(p.cuerpo).toBeInstanceOf(FormData);
    expect(p.cabeceras['Content-Type']).toBeUndefined();
    const partes = p.cuerpo.getParts ? p.cuerpo.getParts() : p.cuerpo._parts;
    const texto = JSON.stringify(partes);
    expect(texto).toContain('file:///f.jpg');
    expect(texto).toContain('image/jpeg');
    expect(texto).toContain('x'.repeat(200));
    expect(texto).not.toContain('x'.repeat(201)); // la descripción se corta en 200
    expect(espera).toHaveBeenCalledWith(expect.any(Function), 60000);
    espera.mockRestore();
  });

  test.each([
    [400, 'archivo_invalido', 'El archivo supera los 2 MB.'],
    [403, 'no_responsable', 'Solo el responsable sube evidencias.'],
    [409, 'periodo_cerrado', 'El trimestre ya se cerró.'],
  ])('subir evidencia: HTTP %i %s', async (status, codigo, mensaje) => {
    instalarServidor({ 'POST /compromisos/9/evidencias/': error(status, codigo, mensaje) });
    await expect(api.subirEvidencia(9, { uri: 'file:///f.jpg' })).rejects.toMatchObject({ codigo, message: mensaje });
  });
});
