/**
 * Pruebas de pantalla de la coordinación (bandeja «Validación», aprobar, rechazar con motivo, doble toque)
 * y de la disposición en tablet (lista y detalle lado a lado).
 */
import { render, screen, userEvent, waitFor } from '@testing-library/react-native';

import App from '../App';
import { confirmar } from '../src/util/confirmar';
import { _reiniciar } from '../src/api/cliente';
import {
  compromisoDetalle,
  compromisoLista,
  conTokenGuardado,
  coordinadora,
  error,
  evidencia,
  funcionario,
  instalarServidor,
  limpiarAlmacen,
  pagina,
  periodo,
  resumenDe,
} from '../pruebas-utiles/servidorFalso';

const conFoto = compromisoLista({ total_evidencias: 1 });
const corregido = compromisoLista({
  id: 1400,
  folio: 'AC-2026-001400',
  titulo: 'Desmalezado de plaza Las Compañías',
  motivo_rechazo: 'La foto está desenfocada',
  corregida: true,
  total_evidencias: 2,
});

const detallePorAprobar = (extra = {}) =>
  compromisoDetalle({ evidencias: [evidencia], total_evidencias: 1, ...extra }, { subir_evidencia: false, mover: false, aprobar: true, estados_posibles: [] });

function rutas(extra = {}) {
  return {
    'GET /yo/': { usuario: coordinadora, periodo },
    'GET /resumen/': resumenDe({ por_aprobar: 2 }),
    'GET /aprobaciones/': pagina([conFoto, corregido]),
    'GET /compromisos/': pagina([conFoto, corregido]),
    'GET /compromisos/1234/': detallePorAprobar(),
    ...extra,
  };
}

// Tamaño de pantalla controlable: teléfono (390 × 844) o tablet (1180 × 820, iPad Air horizontal)
jest.mock('react-native/Libraries/Utilities/useWindowDimensions', () => ({ __esModule: true, default: jest.fn() }));
const dimensiones = require('react-native/Libraries/Utilities/useWindowDimensions').default;

beforeEach(() => {
  limpiarAlmacen();
  _reiniciar();
  conTokenGuardado();
  jest.clearAllMocks();
  dimensiones.mockReturnValue({ width: 390, height: 844, scale: 3, fontScale: 1 });
});

async function abrirBandeja(user) {
  await render(<App />);
  await user.press(await screen.findByTestId('tarjeta-por-aprobar'));
  await screen.findByText('Retiro de escombros en pasaje Los Olivos');
}

async function abrirRevision(user) {
  await abrirBandeja(user);
  await user.press(screen.getByRole('button', { name: /AC-2026-001234/ }));
  return screen.findByRole('button', { name: 'Aprobar' });
}

describe('bandeja «Validación» (coordinación)', () => {
  test('lista los compromisos con foto, con responsable y la marca «corregido»', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirBandeja(user);
    expect(screen.getByText('Desmalezado de plaza Las Compañías')).toBeOnTheScreen();
    expect(screen.getByText('Corregido tras un rechazo')).toBeOnTheScreen();
    expect(screen.getAllByText(/Bruno Castillo Peña · Delegación Rural/)).toHaveLength(2);
    expect(pedidos.de('GET', '/aprobaciones/')[0].consulta.todas).toBeUndefined();
  });

  test('«Todas» incluye los que aún no tienen foto (todas=1); filtro por delegación', async () => {
    const pedidos = instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirBandeja(user);
    await user.press(screen.getByRole('button', { name: 'Todas' }));
    await waitFor(() => expect(pedidos.de('GET', '/aprobaciones/').at(-1).consulta.todas).toBe('1'));
    await user.press(screen.getByRole('button', { name: 'Delegación Rural' }));
    await waitFor(() => expect(pedidos.de('GET', '/aprobaciones/').at(-1).consulta).toMatchObject({ todas: '1', delegacion: 'DEL06' }));
  });

  test('bandeja vacía', async () => {
    instalarServidor(rutas({ 'GET /aprobaciones/': pagina([]) }));
    const user = userEvent.setup();
    await render(<App />);
    await user.press(await screen.findByTestId('tarjeta-por-aprobar'));
    expect(await screen.findByText('No hay compromisos por validar')).toBeOnTheScreen();
  });

  test('aprobar: queda «Validada» con quién y cuándo', async () => {
    const pedidos = instalarServidor(
      rutas({
        'POST /compromisos/1234/aprobacion/': detallePorAprobar({
          validacion: 'VALIDADA',
          validacion_nombre: 'Validada',
          validada_por: 'Elena Muñoz Tapia',
          validada_en: '2026-12-14T11:58:00+00:00',
          permisos: { aprobar: false, subir_evidencia: false, mover: false, estados_posibles: [] },
          mensaje: 'Compromiso aprobado.',
        }),
      }),
    );
    const user = userEvent.setup();
    await abrirRevision(user);
    // la foto se pide con el token en la cabecera (sin él, el servidor responde 401)
    expect(await screen.findByTestId('foto-77')).toHaveProp('source', {
      uri: 'https://3.211.71.204/api/v1/evidencias/77/archivo',
      headers: { Authorization: 'Bearer sgr_prueba' },
    });
    await user.press(screen.getByRole('button', { name: 'Aprobar' }));
    expect(await screen.findByText('Compromiso aprobado.')).toBeOnTheScreen();
    expect(screen.getByTestId('validada-por')).toHaveTextContent(/Validada por Elena Muñoz Tapia/);
    expect(screen.getByTestId('detalle-validacion')).toHaveTextContent('Validada');
    expect(screen.queryByRole('button', { name: 'Aprobar' })).not.toBeOnTheScreen();
    expect(pedidos.de('POST', '/compromisos/1234/aprobacion/')[0].json).toEqual({ decision: 'aprobar' });
  });

  test('rechazar sin motivo: avisa sin llamar al servidor; con motivo: queda rechazado', async () => {
    const pedidos = instalarServidor(
      rutas({
        'POST /compromisos/1234/aprobacion/': (p) =>
          detallePorAprobar({
            validacion: 'RECHAZADA',
            validacion_nombre: 'Rechazada',
            motivo_rechazo: p.json.motivo,
            validada_por: 'Elena Muñoz Tapia',
            validada_en: '2026-12-14T11:58:00+00:00',
            permisos: { aprobar: false, subir_evidencia: false, mover: false, estados_posibles: [] },
            mensaje: 'Compromiso rechazado. El funcionario verá el motivo.',
          }),
      }),
    );
    const user = userEvent.setup();
    await abrirRevision(user);
    await user.press(screen.getByRole('button', { name: 'Rechazar' }));
    await user.press(screen.getByRole('button', { name: 'Confirmar rechazo' }));
    expect(await screen.findByText(/Escribe el motivo del rechazo/)).toBeOnTheScreen();
    expect(pedidos.de('POST', '/compromisos/1234/aprobacion/')).toHaveLength(0);

    await user.type(screen.getByTestId('campo-motivo'), 'La foto no muestra el pasaje despejado');
    await user.press(screen.getByRole('button', { name: 'Confirmar rechazo' }));
    expect(await screen.findByText('Compromiso rechazado. El funcionario verá el motivo.')).toBeOnTheScreen();
    expect(pedidos.de('POST', '/compromisos/1234/aprobacion/')[0].json).toEqual({
      decision: 'rechazar',
      motivo: 'La foto no muestra el pasaje despejado',
    });
    expect(screen.getByTestId('detalle-validacion')).toHaveTextContent('Rechazada');
  });

  test('tocar la foto la abre en grande y tocarla de nuevo la cierra; un PDF se muestra como documento', async () => {
    const pdf = { ...evidencia, id: 78, nombre: 'acta.pdf', tipo: 'application/pdf', es_imagen: false, descripcion: '' };
    instalarServidor(rutas({ 'GET /compromisos/1234/': detallePorAprobar({ evidencias: [evidencia, pdf] }) }));
    const user = userEvent.setup();
    await abrirRevision(user);
    expect(screen.getByText('Documento PDF · acta.pdf')).toBeOnTheScreen();
    await user.press(screen.getByRole('link', { name: 'Abrir acta.pdf en la web' }));
    expect(require('react-native').Linking.openURL).toHaveBeenCalledWith('https://3.211.71.204/actividades/1234/');
    await user.press(screen.getByRole('imagebutton', { name: /Ver foto Pasaje despejado en grande/ }));
    expect(await screen.findByTestId('foto-ampliada')).toBeOnTheScreen();
    await user.press(screen.getByLabelText('Cerrar foto'));
    await waitFor(() => expect(screen.queryByTestId('foto-ampliada')).not.toBeOnTheScreen());
  });

  test('la foto aparece antes que los botones Aprobar / Rechazar', async () => {
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirRevision(user);
    // los títulos de sección aparecen en el orden del árbol de la pantalla
    const titulos = screen.getAllByText(/^(Evidencias \(1\)|Revisión de la evidencia)$/).map((t) => t.props.children);
    expect(titulos).toEqual(['Evidencias (1)', 'Revisión de la evidencia']);
  });

  test('al rechazar avisa que la actividad deja de sumar puntaje', async () => {
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirRevision(user);
    expect(screen.queryByText('La actividad dejará de sumar puntaje.')).not.toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Rechazar' }));
    expect(screen.getByText('La actividad dejará de sumar puntaje.')).toBeOnTheScreen();
  });

  test('insignia «Suma» / «No suma» en la bandeja, el detalle y junto a Aprobar / Rechazar (S-2)', async () => {
    instalarServidor(
      rutas({
        'GET /aprobaciones/': pagina([conFoto, { ...corregido, puntua: false }]),
        'GET /compromisos/1234/': detallePorAprobar({ puntua: false }),
      }),
    );
    const user = userEvent.setup();
    await abrirBandeja(user);
    expect(screen.getByTestId('puntaje-1234')).toHaveTextContent('Suma');
    expect(screen.getByTestId(`puntaje-${corregido.id}`)).toHaveTextContent('No suma');
    await user.press(screen.getByRole('button', { name: /AC-2026-001234/ }));
    expect(await screen.findByTestId('revision-puntaje')).toHaveTextContent('No suma');
    expect(screen.getByTestId('detalle-puntaje')).toHaveTextContent('No suma');
  });

  test('servidor anterior sin «puntua»: no se muestra la insignia', async () => {
    const { puntua, ...sinPuntua } = conFoto;
    expect(puntua).toBe(true);
    instalarServidor(rutas({ 'GET /aprobaciones/': pagina([sinPuntua]) }));
    const user = userEvent.setup();
    await abrirBandeja(user);
    expect(screen.queryByTestId('puntaje-1234')).not.toBeOnTheScreen();
  });

  test('aprobar sin foto pide confirmación; al cancelar no se llama al servidor', async () => {
    confirmar.mockResolvedValueOnce(false);
    const pedidos = instalarServidor(rutas({ 'GET /compromisos/1234/': detallePorAprobar({ evidencias: [], total_evidencias: 0 }) }));
    const user = userEvent.setup();
    await abrirRevision(user);
    await user.press(screen.getByRole('button', { name: 'Aprobar' }));
    expect(confirmar).toHaveBeenCalledWith('¿Aprobar sin foto?', 'Este compromiso no tiene evidencia.', 'Sí, aprobar');
    expect(pedidos.de('POST', '/compromisos/1234/aprobacion/')).toHaveLength(0);
  });

  test('con foto se aprueba sin preguntar', async () => {
    instalarServidor(rutas({ 'POST /compromisos/1234/aprobacion/': detallePorAprobar({ validacion: 'VALIDADA', validacion_nombre: 'Validada', permisos: { aprobar: false }, mensaje: 'Compromiso aprobado.' }) }));
    const user = userEvent.setup();
    await abrirRevision(user);
    await user.press(screen.getByRole('button', { name: 'Aprobar' }));
    expect(await screen.findByText('Compromiso aprobado.')).toBeOnTheScreen();
    expect(confirmar).not.toHaveBeenCalled();
  });

  test('cancelar el rechazo vuelve a los botones', async () => {
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirRevision(user);
    await user.press(screen.getByRole('button', { name: 'Rechazar' }));
    await user.press(screen.getByRole('button', { name: 'Cancelar' }));
    expect(screen.getByRole('button', { name: 'Aprobar' })).toBeOnTheScreen();
  });

  test('doble toque o la web se adelantó (409 ya_decidido): mensaje y recarga sin caerse', async () => {
    let decidido = false;
    const pedidos = instalarServidor(
      rutas({
        'GET /compromisos/1234/': () =>
          decidido
            ? detallePorAprobar({ validacion: 'VALIDADA', validacion_nombre: 'Validada', validada_por: 'Ana Rojas Miranda', validada_en: '2026-12-14T11:57:00+00:00', permisos: { aprobar: false } })
            : detallePorAprobar(),
        'POST /compromisos/1234/aprobacion/': () => {
          decidido = true;
          return error(409, 'ya_decidido', 'Este compromiso ya fue aprobado.');
        },
      }),
    );
    const user = userEvent.setup();
    await abrirRevision(user);
    await user.press(screen.getByRole('button', { name: 'Aprobar' }));
    expect(await screen.findByText('Este compromiso ya fue aprobado.')).toBeOnTheScreen();
    expect(await screen.findByText(/Validada por Ana Rojas Miranda/)).toBeOnTheScreen();
    expect(pedidos.de('POST', '/compromisos/1234/aprobacion/')).toHaveLength(1);
  });

  test('nadie aprueba lo propio (403 propio): muestra el mensaje del servidor', async () => {
    instalarServidor(rutas({ 'POST /compromisos/1234/aprobacion/': error(403, 'propio', 'No puede aprobar sus propios compromisos.') }));
    const user = userEvent.setup();
    await abrirRevision(user);
    await user.press(screen.getByRole('button', { name: 'Aprobar' }));
    expect(await screen.findByText('No puede aprobar sus propios compromisos.')).toBeOnTheScreen();
  });

  test('compromiso fuera de alcance (404): mensaje con reintentar', async () => {
    instalarServidor(rutas({ 'GET /compromisos/1234/': error(404, 'no_encontrado', 'El compromiso no existe o no está a su alcance.') }));
    const user = userEvent.setup();
    await abrirBandeja(user);
    await user.press(screen.getByRole('button', { name: /AC-2026-001234/ }));
    expect(await screen.findByText('El compromiso no existe o no está a su alcance.')).toBeOnTheScreen();
  });
});

test('teléfono: sin vista dividida y cifras en 2 columnas', async () => {
  instalarServidor(rutas());
  await render(<App />);
  expect(await screen.findByTestId('cifra-total')).toHaveStyle({ width: Math.floor((390 - 62 - 10) / 2) });
  const user = userEvent.setup();
  await user.press(screen.getByTestId('tarjeta-por-aprobar'));
  await screen.findByText('Retiro de escombros en pasaje Los Olivos');
  expect(screen.queryByTestId('vista-dividida')).not.toBeOnTheScreen();
});

describe('tablet', () => {
  beforeEach(() => {
    dimensiones.mockReturnValue({ width: 1180, height: 820, scale: 2, fontScale: 1 });
  });

  test('lista y detalle lado a lado: al tocar una tarjeta el detalle aparece a la derecha', async () => {
    instalarServidor(rutas());
    const user = userEvent.setup();
    await abrirBandeja(user);
    expect(screen.getByTestId('vista-dividida')).toBeOnTheScreen();
    expect(screen.getByText('Elige un compromiso')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: /AC-2026-001234/ }));
    expect(await screen.findByRole('button', { name: 'Aprobar' })).toBeOnTheScreen();
    // la lista sigue visible junto al detalle
    expect(screen.getByText('Desmalezado de plaza Las Compañías')).toBeOnTheScreen();
  });

  test('al aprobar en la tablet la bandeja se recarga en el mismo momento', async () => {
    let aprobado = false;
    const pedidos = instalarServidor(
      rutas({
        'GET /aprobaciones/': () => pagina(aprobado ? [corregido] : [conFoto, corregido]),
        'POST /compromisos/1234/aprobacion/': () => {
          aprobado = true;
          return detallePorAprobar({ validacion: 'VALIDADA', validacion_nombre: 'Validada', validada_por: 'Elena Muñoz Tapia', validada_en: '2026-12-14T11:58:00+00:00', permisos: { aprobar: false }, mensaje: 'Compromiso aprobado.' });
        },
      }),
    );
    const user = userEvent.setup();
    await abrirBandeja(user);
    await user.press(screen.getByRole('button', { name: /AC-2026-001234/ }));
    await user.press(await screen.findByRole('button', { name: 'Aprobar' }));
    expect(await screen.findByText('Compromiso aprobado.')).toBeOnTheScreen();
    await waitFor(() => expect(pedidos.de('GET', '/aprobaciones/').length).toBe(2));
    await waitFor(() => expect(screen.getByTestId('contador')).toHaveTextContent('1 compromiso'));
  });

  test('funcionario en tablet: sube la foto desde el panel derecho', async () => {
    instalarServidor({
      'GET /yo/': { usuario: funcionario, periodo },
      'GET /resumen/': resumenDe(),
      'GET /compromisos/': pagina([compromisoLista()]),
      'GET /compromisos/1234/': compromisoDetalle(),
      'POST /compromisos/1234/evidencias/': { mensaje: 'Evidencia adjuntada.', volvio_a_revision: false },
    });
    const user = userEvent.setup();
    await render(<App />);
    await user.press(await screen.findByRole('button', { name: 'Ver mis compromisos' }));
    await user.press(await screen.findByRole('button', { name: /AC-2026-001234/ }));
    await user.press(await screen.findByRole('button', { name: 'Tomar foto' }));
    await user.press(await screen.findByRole('button', { name: 'Subir foto' }));
    expect(await screen.findByText('Evidencia adjuntada.')).toBeOnTheScreen();
    expect(screen.getByTestId('vista-dividida')).toBeOnTheScreen();
  });

  test('las cifras del inicio usan 4 columnas en tablet', async () => {
    instalarServidor(rutas());
    await render(<App />);
    const cifra = await screen.findByTestId('cifra-total');
    // (1180 → contenido máx. 900) − 62 de márgenes − 3 separaciones de 10, entre 4
    expect(cifra).toHaveStyle({ width: Math.floor((900 - 62 - 30) / 4) });
  });
});
