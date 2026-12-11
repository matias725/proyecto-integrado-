/**
 * Pruebas de pantalla del funcionario: lista de compromisos (filtros, búsqueda, vencidos, páginas)
 * y detalle (tomar o elegir foto, subirla, marcar realizado y errores del servidor).
 */
import { render, screen, userEvent, waitFor } from '@testing-library/react-native';
import * as ImagePicker from 'expo-image-picker';

import App from '../App';
import { confirmar } from '../src/util/confirmar';
import { _reiniciar } from '../src/api/cliente';
import {
  compromisoDetalle,
  compromisoLista,
  conTokenGuardado,
  error,
  evidencia,
  funcionario,
  instalarServidor,
  limpiarAlmacen,
  pagina,
  periodo,
  respuesta,
  resumenDe,
} from '../pruebas-utiles/servidorFalso';

beforeEach(() => {
  limpiarAlmacen();
  _reiniciar();
  conTokenGuardado();
  jest.clearAllMocks();
});

const otro = compromisoLista({
  id: 1300,
  folio: 'AC-2026-001300',
  titulo: 'Taller de reciclaje en sede vecinal',
  estado: 'PENDIENTE',
  estado_nombre: 'Pendiente',
  vencida: false,
  plazo: null,
  total_evidencias: 2,
});

function rutas(extra = {}) {
  return {
    'GET /yo/': { usuario: funcionario, periodo },
    'GET /resumen/': resumenDe(),
    'GET /compromisos/': pagina([compromisoLista(), otro]),
    'GET /compromisos/1234/': compromisoDetalle(),
    ...extra,
  };
}

async function abrirLista(user) {
  await render(<App />);
  await screen.findByText('Hola, Bruno');
  await user.press(screen.getByRole('button', { name: 'Ver mis compromisos' }));
  await screen.findByText('Retiro de escombros en pasaje Los Olivos');
}

async function abrirDetalle(user) {
  await abrirLista(user);
  await user.press(screen.getByRole('button', { name: /AC-2026-001234/ }));
  return screen.findByTestId('detalle-titulo');
}

describe('lista de compromisos', () => {
  test('muestra folio, estado, vencido y cantidad de fotos', async () => {
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirLista(user);
    expect(screen.getByText('AC-2026-001234')).toBeOnTheScreen();
    expect(screen.getByText('Vencida · 4 días de atraso')).toBeOnTheScreen();
    expect(screen.getByTestId('fotos-1234')).toHaveTextContent('Sin foto');
    expect(screen.getByText('2 fotos')).toBeOnTheScreen();
    expect(screen.getByTestId('contador')).toHaveTextContent('2 compromisos');
    expect(screen.getByRole('button', { name: /AC-2026-001234.*vencido/ })).toBeOnTheScreen();
    // vencida con fondo rojo claro, como la web; la que está a tiempo, en blanco
    expect(screen.getByTestId('compromiso-1234')).toHaveStyle({ backgroundColor: '#F9E8E7', borderLeftWidth: 5 });
    expect(screen.getByTestId('compromiso-1300')).toHaveStyle({ backgroundColor: '#FFFFFF' });
  });

  test('filtro «Vencidos» y por estado se envían a la API; tocar de nuevo lo quita', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirLista(user);
    await user.press(screen.getByRole('button', { name: 'Vencidos' }));
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta.plazo).toBe('vencidas'));
    await user.press(screen.getByRole('button', { name: 'Realizado' }));
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta).toMatchObject({ plazo: 'vencidas', estado: 'REALIZADO' }));
    await user.press(screen.getByRole('button', { name: 'Vencidos' }));
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta.plazo).toBeUndefined());
    expect(screen.getByRole('button', { name: 'Realizado' })).toBeSelected();
  });

  test('búsqueda por texto o folio', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirLista(user);
    await user.type(screen.getByLabelText('Buscar compromisos'), '1234');
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta.q).toBe('1234'));
  });

  test('desde las cifras del inicio se abre la lista ya filtrada', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await render(<App />);
    await user.press(await screen.findByLabelText('Vencidos: 9'));
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta.plazo).toBe('vencidas'));
    expect(await screen.findByRole('button', { name: 'Vencidos' })).toBeSelected();
  });

  test('tocar la cifra «Sin foto» abre la lista con evidencia=sin; el chip la quita (S-3)', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await render(<App />);
    await user.press(await screen.findByLabelText('Sin foto: 17'));
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta.evidencia).toBe('sin'));
    const chip = await screen.findByTestId('filtro-sin-foto');
    expect(chip).toBeSelected();
    await user.press(chip);
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').at(-1).consulta.evidencia).toBeUndefined());
  });

  test('sin resultados: mensaje amable', async () => {
    instalarServidor(rutas({ 'GET /compromisos/': pagina([]) }));
    const user = userEvent.setup();
    await render(<App />);
    await screen.findByText('Hola, Bruno');
    await user.press(screen.getByRole('button', { name: 'Ver mis compromisos' }));
    expect(await screen.findByText('No hay compromisos con estos filtros')).toBeOnTheScreen();
  });

  test('error de conexión en la lista: aviso con reintentar', async () => {
    let falla = true;
    instalarServidor(
      rutas({
        'GET /compromisos/': () => {
          if (falla) throw new TypeError('Network request failed');
          return pagina([compromisoLista()]);
        },
      }),
    );
    const user = userEvent.setup();
    await render(<App />);
    await screen.findByText('Hola, Bruno');
    await user.press(screen.getByRole('button', { name: 'Ver mis compromisos' }));
    expect(await screen.findByText(/No se pudo conectar con el servidor/)).toBeOnTheScreen();
    falla = false;
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByText('Retiro de escombros en pasaje Los Olivos')).toBeOnTheScreen();
  });
});

describe('detalle del compromiso (funcionario)', () => {
  test('muestra datos, historial y los botones que permite el servidor', async () => {
    instalarServidor(rutas());
    const user = userEvent.setup();
    expect(await abrirDetalle(user)).toHaveTextContent('Retiro de escombros en pasaje Los Olivos');
    expect(screen.getByText('La vecina pide retirar escombros que bloquean el pasaje.')).toBeOnTheScreen();
    expect(screen.getByText('Se coordinó con la cuadrilla')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Tomar foto' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Elegir de la galería' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Marcar realizado' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Vencido' })).toBeOnTheScreen();
    // el funcionario no aprueba
    expect(screen.queryByRole('button', { name: 'Aprobar' })).not.toBeOnTheScreen();
  });

  test('«Ver en la web» abre la ficha del compromiso en el navegador', async () => {
    const { Linking } = require('react-native');
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Ver en la web' }));
    expect(Linking.openURL).toHaveBeenCalledWith('https://3.211.71.204/actividades/1234/');
  });

  test('sin permisos (período cerrado): no muestra acciones', async () => {
    instalarServidor(
      rutas({
        'GET /compromisos/1234/': compromisoDetalle(
          { periodo: { ...periodo, abierto: false } },
          { subir_evidencia: false, mover: false, estados_posibles: [] },
        ),
      }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    expect(screen.getByText(/está cerrado: solo lectura/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Tomar foto' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Marcar realizado' })).not.toBeOnTheScreen();
  });

  test('tomar foto, revisarla y subirla: «Evidencia adjuntada» y la foto aparece', async () => {
    let subida = false;
    const pedidos = instalarServidor(
      rutas({
        'GET /compromisos/1234/': () => compromisoDetalle(subida ? { evidencias: [evidencia], total_evidencias: 1 } : {}),
        'POST /compromisos/1234/evidencias/': () => {
          subida = true;
          return respuesta(201, { evidencia, volvio_a_revision: false, compromiso: { id: 1234 }, mensaje: 'Evidencia adjuntada.' });
        },
      }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Tomar foto' }));
    expect(await screen.findByTestId('vista-previa')).toBeOnTheScreen();
    expect(ImagePicker.launchCameraAsync).toHaveBeenCalled();
    await user.type(screen.getByTestId('campo-descripcion'), 'Pasaje despejado');
    await user.press(screen.getByRole('button', { name: 'Subir foto' }));
    expect(await screen.findByText('Evidencia adjuntada.')).toBeOnTheScreen();
    expect(await screen.findByTestId('evidencia-77')).toBeOnTheScreen();
    const envio = pedidos.de('POST', '/compromisos/1234/evidencias/')[0];
    expect(JSON.stringify(envio.cuerpo.getParts())).toContain('file:///reducida.jpg');
    expect(JSON.stringify(envio.cuerpo.getParts())).toContain('Pasaje despejado');
    expect(screen.queryByTestId('vista-previa')).not.toBeOnTheScreen();
  });

  test('descartar la foto elegida no sube nada', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Elegir de la galería' }));
    await screen.findByTestId('vista-previa');
    await user.press(screen.getByRole('button', { name: 'Descartar' }));
    expect(screen.getByRole('button', { name: 'Tomar foto' })).toBeOnTheScreen();
    expect(pedidos.de('POST', '/compromisos/1234/evidencias/')).toHaveLength(0);
  });

  test('cancelar la cámara no muestra error', async () => {
    ImagePicker.launchCameraAsync.mockResolvedValueOnce({ canceled: true });
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Tomar foto' }));
    expect(screen.queryByTestId('vista-previa')).not.toBeOnTheScreen();
    expect(screen.queryByRole('alert')).not.toBeOnTheScreen();
  });

  test('sin permiso de cámara: mensaje claro', async () => {
    ImagePicker.requestCameraPermissionsAsync.mockResolvedValueOnce({ granted: false });
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Tomar foto' }));
    expect(await screen.findByText(/permiso para usar la cámara/)).toBeOnTheScreen();
  });

  test('archivo rechazado por el servidor: muestra su mensaje y conserva la foto para reintentar', async () => {
    instalarServidor(
      rutas({ 'POST /compromisos/1234/evidencias/': error(400, 'archivo_invalido', 'El archivo supera el máximo de 2 MB.') }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Tomar foto' }));
    await user.press(await screen.findByRole('button', { name: 'Subir foto' }));
    expect(await screen.findByText('El archivo supera el máximo de 2 MB.')).toBeOnTheScreen();
    expect(screen.getByTestId('vista-previa')).toBeOnTheScreen();
  });

  test('compromiso rechazado: muestra el motivo y que una nueva foto lo corrige', async () => {
    instalarServidor(
      rutas({
        'GET /compromisos/1234/': compromisoDetalle({
          validacion: 'RECHAZADA',
          validacion_nombre: 'Rechazada',
          motivo_rechazo: 'La foto no muestra el pasaje',
          evidencias: [evidencia],
        }),
        'POST /compromisos/1234/evidencias/': respuesta(201, {
          volvio_a_revision: true,
          mensaje: 'Evidencia adjuntada. El compromiso volvió a revisión.',
        }),
      }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    expect(screen.getByTestId('motivo-rechazo')).toHaveTextContent(/La foto no muestra el pasaje.*nueva foto/);
    await user.press(screen.getByRole('button', { name: 'Tomar foto' }));
    await user.press(await screen.findByRole('button', { name: 'Subir foto' }));
    expect(await screen.findByText('Evidencia adjuntada. El compromiso volvió a revisión.')).toBeOnTheScreen();
  });

  test('marcar realizado con observación', async () => {
    let realizado = false;
    const pedidos = instalarServidor(
      rutas({
        'GET /compromisos/1234/': () =>
          realizado
            ? compromisoDetalle({ estado: 'REALIZADO', estado_nombre: 'Realizado' }, { estados_posibles: ['INGRESADO', 'PENDIENTE', 'EN_PROCESO'] })
            : compromisoDetalle(),
        'POST /compromisos/1234/estado/': () => {
          realizado = true;
          return { id: 1234, estado: 'REALIZADO' };
        },
      }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.type(screen.getByTestId('campo-observacion'), 'Escombros retirados');
    await user.press(screen.getByRole('button', { name: 'Marcar realizado' }));
    expect(await screen.findByText('Compromiso movido a «Realizado».')).toBeOnTheScreen();
    expect(pedidos.de('POST', '/compromisos/1234/estado/')[0].json).toEqual({ estado: 'REALIZADO', observacion: 'Escombros retirados' });
    await waitFor(() => expect(screen.getByTestId('detalle-estado')).toHaveTextContent('Realizado'));
    expect(screen.queryByRole('button', { name: 'Marcar realizado' })).not.toBeOnTheScreen();
  });

  test('marcar realizado pide confirmación como el TUBO de la web; al cancelar no se llama a la API', async () => {
    confirmar.mockResolvedValueOnce(false);
    const pedidos = instalarServidor(rutas({ 'POST /compromisos/1234/estado/': { id: 1234 } }));
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Marcar realizado' }));
    expect(confirmar).toHaveBeenCalledWith(
      '¿Marcar AC-2026-001234 como realizada?',
      'La solicitud se cierra con la fecha de hoy y suma a la tasa de resolución. Todavía no tiene foto de evidencia.',
      'Sí, realizada',
    );
    expect(pedidos.de('POST', '/compromisos/1234/estado/')).toHaveLength(0);
    expect(screen.getByTestId('detalle-estado')).toHaveTextContent('En proceso');
  });

  test('con foto, la confirmación no menciona la falta de evidencia', async () => {
    instalarServidor(rutas({ 'GET /compromisos/1234/': compromisoDetalle({ evidencias: [evidencia] }), 'POST /compromisos/1234/estado/': { id: 1234 } }));
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Marcar realizado' }));
    expect(await screen.findByText('Compromiso movido a «Realizado».')).toBeOnTheScreen();
    expect(confirmar.mock.calls[0][1]).toBe('La solicitud se cierra con la fecha de hoy y suma a la tasa de resolución.');
  });

  test('pasar a «Vencido» pide confirmación con el texto de la web', async () => {
    confirmar.mockResolvedValueOnce(false);
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Vencido' }));
    expect(confirmar).toHaveBeenCalledWith(
      '¿Pasar AC-2026-001234 a «Vencido»?',
      'La fecha de compromiso pasó sin que se realizara. El cambio queda en el historial de la solicitud.',
      'Sí, vencida',
      { peligro: true },
    );
    expect(pedidos.de('POST', '/compromisos/1234/estado/')).toHaveLength(0);
  });

  test('mover a Pendiente o Ingresado no pregunta', async () => {
    instalarServidor(rutas({ 'POST /compromisos/1234/estado/': { id: 1234 } }));
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Pendiente' }));
    expect(await screen.findByText('Compromiso movido a «Pendiente».')).toBeOnTheScreen();
    expect(confirmar).not.toHaveBeenCalled();
  });

  test('mover a «Vencido» con la fecha vigente: el servidor lo rechaza y se muestra el motivo', async () => {
    instalarServidor(
      rutas({ 'POST /compromisos/1234/estado/': error(400, 'estado', 'No se puede marcar como vencido antes de la fecha de compromiso.') }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Vencido' }));
    expect(await screen.findByText('No se puede marcar como vencido antes de la fecha de compromiso.')).toBeOnTheScreen();
  });

  test('período cerrado mientras se usaba: muestra el mensaje y recarga el detalle', async () => {
    const pedidos = instalarServidor(
      rutas({ 'POST /compromisos/1234/estado/': error(409, 'periodo_cerrado', 'El trimestre ya se cerró.') }),
    );
    const user = userEvent.setup();
    await abrirDetalle(user);
    const antes = pedidos.de('GET', '/compromisos/1234/').length;
    await user.press(screen.getByRole('button', { name: 'Marcar realizado' }));
    expect(await screen.findByText('El trimestre ya se cerró.')).toBeOnTheScreen();
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/1234/').length).toBe(antes + 1));
  });

  test('al volver a la lista se recarga para reflejar el cambio', async () => {
    const pedidos = instalarServidor(rutas({ 'POST /compromisos/1234/estado/': { id: 1234 } }));
    const user = userEvent.setup();
    await abrirDetalle(user);
    await user.press(screen.getByRole('button', { name: 'Marcar realizado' }));
    await screen.findByText('Compromiso movido a «Realizado».');
    const antes = pedidos.de('GET', '/compromisos/').length;
    // tocar la pestaña activa vuelve a la lista (igual que el botón atrás)
    await user.press(screen.getByRole('button', { name: /^Compromisos/ }));
    await waitFor(() => expect(pedidos.de('GET', '/compromisos/').length).toBe(antes + 1));
  });
});
