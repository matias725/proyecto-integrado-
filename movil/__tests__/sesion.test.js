/**
 * Pruebas de pantalla: inicio de sesión, reapertura con el token guardado, token vencido,
 * sin conexión y cerrar sesión. Se renderiza la app completa contra un servidor falso.
 */
import { render, screen, userEvent } from '@testing-library/react-native';

import App from '../App';
import { _reiniciar } from '../src/api/cliente';
import {
  conTokenGuardado,
  coordinadora,
  cumplimientoDe,
  equipoDe,
  error,
  funcionario,
  instalarServidor,
  limpiarAlmacen,
  periodo,
  respuesta,
  resumenDe,
} from '../pruebas-utiles/servidorFalso';

beforeEach(() => {
  limpiarAlmacen();
  _reiniciar();
});

const rutasFuncionario = (extra = {}) => ({
  'POST /sesion/': { token: 'sgr_nuevo', tipo: 'Bearer', vence: '2026-12-18T00:00:00+00:00', usuario: funcionario },
  'GET /yo/': { usuario: funcionario, periodo, sesion_vence: '2026-12-18T00:00:00+00:00' },
  'GET /resumen/': resumenDe(),
  'DELETE /sesion/': respuesta(204, undefined),
  ...extra,
});

test('sin token guardado muestra el inicio de sesión', async () => {
  instalarServidor(rutasFuncionario());
  await render(<App />);
  expect(await screen.findByRole('button', { name: 'Ingresar' })).toBeOnTheScreen();
  expect(screen.getByLabelText('Usuario o correo')).toBeOnTheScreen();
});

test('campos vacíos: avisa sin llamar al servidor', async () => {
  const pedidos = instalarServidor(rutasFuncionario());
  const user = userEvent.setup();
  await render(<App />);
  await user.press(await screen.findByRole('button', { name: 'Ingresar' }));
  expect(await screen.findByText('Escribe tu usuario (o correo) y tu contraseña.')).toBeOnTheScreen();
  expect(pedidos.de('POST', '/sesion/')).toHaveLength(0);
});

test('contraseña incorrecta: muestra el mensaje del servidor y borra la clave escrita', async () => {
  instalarServidor(rutasFuncionario({ 'POST /sesion/': error(401, 'credenciales', 'Usuario, correo o contraseña incorrectos.') }));
  const user = userEvent.setup();
  await render(<App />);
  await user.type(await screen.findByLabelText('Usuario o correo'), 'bcastillo');
  await user.type(screen.getByLabelText('Contraseña'), 'mala');
  await user.press(screen.getByRole('button', { name: 'Ingresar' }));
  expect(await screen.findByText('Usuario, correo o contraseña incorrectos.')).toBeOnTheScreen();
  expect(screen.getByLabelText('Contraseña')).toHaveDisplayValue('');
});

test('cuenta bloqueada: muestra el aviso del servidor', async () => {
  instalarServidor(rutasFuncionario({ 'POST /sesion/': error(423, 'bloqueada', 'Cuenta bloqueada por 10 minutos tras 5 intentos fallidos.') }));
  const user = userEvent.setup();
  await render(<App />);
  await user.type(await screen.findByLabelText('Usuario o correo'), 'bcastillo');
  await user.type(screen.getByLabelText('Contraseña'), 'x');
  await user.press(screen.getByRole('button', { name: 'Ingresar' }));
  expect(await screen.findByText(/bloqueada por 10 minutos/)).toBeOnTheScreen();
});

test('inicio correcto: entra a la pantalla de inicio con nombre, rol y números', async () => {
  const pedidos = instalarServidor(rutasFuncionario());
  const user = userEvent.setup();
  await render(<App />);
  await user.type(await screen.findByLabelText('Usuario o correo'), 'bcastillo');
  await user.type(screen.getByLabelText('Contraseña'), 'clave');
  await user.press(screen.getByRole('button', { name: 'Ingresar' }));
  expect(await screen.findByText('Hola, Bruno')).toBeOnTheScreen();
  expect(screen.getByText('Funcionario · Gestor social')).toBeOnTheScreen();
  expect(await screen.findByLabelText('Vencidos: 9')).toBeOnTheScreen();
  expect(screen.getByLabelText('Total: 29')).toBeOnTheScreen();
  // 11 realizados de 29 = 38 %: bajo 48 %, en rojo como en la web
  expect(screen.getByLabelText('Tasa de resolución: 38 %')).toHaveTextContent(/Realizados 11 de 29/);
  // S-1: «Mi cumplimiento» como el tablero de la web, bajo el mínimo en ámbar
  const cumplimiento = screen.getByLabelText('Mi cumplimiento: 72,5 %');
  expect(cumplimiento).toHaveTextContent(/Mínimo exigido 80 % · tope 120 %/);
  expect(cumplimiento).toHaveTextContent(/Esperado al día: 78,3 % · día 72 de 92/);
  expect(cumplimiento).toHaveTextContent(/Bajo el mínimo exigido/);
  expect(pedidos.de('POST', '/sesion/')[0].json.dispositivo).toMatch(/^App SGR/);
  // el funcionario no aprueba: no ve la pestaña «Validación»
  expect(screen.queryByText('Validación')).not.toBeOnTheScreen();
});

test('al reabrir la app con el token guardado entra directo', async () => {
  conTokenGuardado();
  const pedidos = instalarServidor(rutasFuncionario());
  await render(<App />);
  expect(await screen.findByText('Hola, Bruno')).toBeOnTheScreen();
  expect(pedidos.de('GET', '/yo/')).toHaveLength(1);
  expect(pedidos.de('POST', '/sesion/')).toHaveLength(0);
});

test('token vencido al reabrir: vuelve al inicio de sesión', async () => {
  conTokenGuardado();
  instalarServidor(rutasFuncionario({ 'GET /yo/': error(401, 'token_invalido', 'Su sesión no es válida o ya venció.') }));
  await render(<App />);
  expect(await screen.findByRole('button', { name: 'Ingresar' })).toBeOnTheScreen();
});

test('sesión revocada mientras se usa la app: vuelve al inicio de sesión con aviso', async () => {
  conTokenGuardado();
  instalarServidor(rutasFuncionario({ 'GET /resumen/': error(401, 'token_invalido', 'Su sesión no es válida o ya venció.') }));
  await render(<App />);
  expect(await screen.findByText(/Tu sesión venció o se cerró/)).toBeOnTheScreen();
  expect(screen.getByRole('button', { name: 'Ingresar' })).toBeOnTheScreen();
});

test('sin conexión al abrir: aviso y reintentar, sin cerrarse', async () => {
  conTokenGuardado();
  let conectado = false;
  global.fetch = jest.fn(async (url) => {
    if (!conectado) throw new TypeError('Network request failed');
    const ruta = new URL(url).pathname;
    if (ruta.endsWith('/yo/')) return respuesta(200, { usuario: funcionario, periodo });
    return respuesta(200, resumenDe());
  });
  const user = userEvent.setup();
  await render(<App />);
  expect(await screen.findByText('Sin conexión con el servidor')).toBeOnTheScreen();
  expect(screen.getByText(/laboratorio está encendido/)).toBeOnTheScreen();
  conectado = true;
  await user.press(screen.getByRole('button', { name: 'Reintentar' }));
  expect(await screen.findByText('Hola, Bruno')).toBeOnTheScreen();
});

test('cerrar sesión invalida el token y vuelve al inicio de sesión', async () => {
  conTokenGuardado('sgr_activo');
  const pedidos = instalarServidor(rutasFuncionario());
  const user = userEvent.setup();
  await render(<App />);
  await screen.findByText('Hola, Bruno');
  await user.press(screen.getByRole('button', { name: /Cuenta/ }));
  expect(await screen.findByTestId('cuenta-nombre')).toHaveTextContent('Bruno Castillo Peña');
  await user.press(screen.getByRole('button', { name: 'Cerrar sesión' }));
  expect(await screen.findByRole('button', { name: 'Ingresar' })).toBeOnTheScreen();
  const salida = pedidos.de('DELETE', '/sesion/');
  expect(salida).toHaveLength(1);
  expect(salida[0].cabeceras.Authorization).toBe('Bearer sgr_activo');
  expect(require('expo-secure-store').__datos.has('sgr_token')).toBe(false);
});

test('coordinación: ve «Por validar» con el número pendiente y la pestaña «Validación»', async () => {
  conTokenGuardado();
  instalarServidor({
    'GET /yo/': { usuario: coordinadora, periodo },
    'GET /resumen/': resumenDe({ por_aprobar: 4 }),
  });
  await render(<App />);
  expect(await screen.findByText('Hola, Elena')).toBeOnTheScreen();
  expect(await screen.findByTestId('tarjeta-por-aprobar')).toHaveTextContent(/4/);
  // tarjeta «Por validar» en el inicio y pestaña «Validación», como el menú de la web
  expect(screen.getByRole('button', { name: /Por validar/ })).toBeOnTheScreen();
  expect(screen.getByRole('button', { name: /^Validación/ })).toBeOnTheScreen();
});

test('coordinación sin metas propias: ve «Resultado del equipo» y no «Mi cumplimiento» (S-1)', async () => {
  conTokenGuardado();
  instalarServidor({
    'GET /yo/': { usuario: coordinadora, periodo },
    'GET /resumen/': resumenDe({
      por_aprobar: 4,
      cumplimiento: cumplimientoDe({ porcentaje: null, color: 'neutro', sin_metas: true, bajo_minimo: false, equipo: equipoDe() }),
    }),
  });
  await render(<App />);
  const equipo = await screen.findByLabelText('Resultado del equipo: 65,1 %');
  expect(equipo).toHaveTextContent(/5 integrantes · 2 bajo el mínimo/);
  expect(equipo).toHaveTextContent(/Esperado al día: 78,3 %/);
  expect(screen.queryByText('Mi cumplimiento')).not.toBeOnTheScreen();
});

test('opciones del servidor: guarda la dirección nueva y prueba la conexión', async () => {
  const pedidos = instalarServidor({ 'GET /': { api: 'SGR · Municipalidad de La Serena', version: 1, sistema: 'ev4-4.0.0' } });
  const user = userEvent.setup();
  await render(<App />);
  await user.press(await screen.findByText('Opciones del servidor'));
  const campo = screen.getByTestId('campo-servidor');
  await user.clear(campo);
  await user.type(campo, '3.211.71.204');
  await user.press(screen.getByRole('button', { name: 'Guardar y probar conexión' }));
  expect(await screen.findByText(/Conectado: SGR · Municipalidad de La Serena \(ev4-4.0.0\)/)).toBeOnTheScreen();
  expect(pedidos[0].url).toBe('https://3.211.71.204/api/v1/');
});

test('«¿Olvidaste tu contraseña?» abre la recuperación de la web en el mismo servidor', async () => {
  const { Linking } = require('react-native');
  instalarServidor({});
  const user = userEvent.setup();
  await render(<App />);
  await user.press(await screen.findByRole('link', { name: /Olvidaste tu contraseña/ }));
  expect(Linking.openURL).toHaveBeenCalledWith('https://3.211.71.204/recuperar/');
});
