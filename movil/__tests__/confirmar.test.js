/** La confirmación usa Alert.alert con «Cancelar» y el botón de la acción, y resuelve según lo que se toque. */
jest.unmock('../src/util/confirmar');

const mockAlerta = jest.fn();
jest.mock('react-native/Libraries/Alert/Alert', () => ({ __esModule: true, default: { alert: (...a) => mockAlerta(...a) } }));

const { confirmar } = require('../src/util/confirmar');

beforeEach(() => mockAlerta.mockReset());

test.each([
  ['Sí, realizada', true],
  ['Cancelar', false],
])('tocar «%s» resuelve %s', async (boton, esperado) => {
  mockAlerta.mockImplementation((titulo, texto, botones) => botones.find((b) => b.text === boton).onPress());
  await expect(confirmar('¿Marcar AC-1 como realizada?', 'Texto', 'Sí, realizada')).resolves.toBe(esperado);
  expect(mockAlerta).toHaveBeenCalledWith('¿Marcar AC-1 como realizada?', 'Texto', expect.any(Array), expect.objectContaining({ cancelable: true }));
});

test('cerrar el aviso sin elegir cuenta como cancelar', async () => {
  mockAlerta.mockImplementation((t, x, b, opciones) => opciones.onDismiss());
  await expect(confirmar('¿Seguro?', 'Texto')).resolves.toBe(false);
});

test('acción peligrosa usa el estilo destructive', async () => {
  mockAlerta.mockImplementation((t, x, botones) => botones[1].onPress());
  await confirmar('¿Rechazar?', 'Texto', 'Sí', { peligro: true });
  expect(mockAlerta.mock.calls[0][2][1].style).toBe('destructive');
});
