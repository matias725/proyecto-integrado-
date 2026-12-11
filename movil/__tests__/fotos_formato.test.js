/** Pruebas de la foto (permisos, cancelar, reducción a 1600 px) y de los formatos de fecha y tamaño. */
import * as ImagePicker from 'expo-image-picker';

import { ANCHO_MAXIMO, anchoReducido, obtenerFoto } from '../src/api/fotos';
import { esAncho } from '../src/util/disposicion';
import { tasaResolucion } from '../src/pantallas/Inicio';
import { colorEstado, fecha, fechaHora, nombreEstado, plural, primerNombre, tamano } from '../src/util/formato';

// simulador de expo-image-manipulator definido en jest.setup.js
const Manipulador = jest.requireMock('expo-image-manipulator');

beforeEach(() => jest.clearAllMocks());

describe('foto de evidencia', () => {
  test('una foto de cámara de 4000 px se reduce a 1600 px y se guarda como JPG', async () => {
    const f = await obtenerFoto('camara');
    expect(ImagePicker.requestCameraPermissionsAsync).toHaveBeenCalled();
    expect(ImagePicker.launchCameraAsync).toHaveBeenCalledWith(expect.objectContaining({ mediaTypes: ['images'] }));
    expect(Manipulador.ImageManipulator.manipulate).toHaveBeenCalledWith('file:///camara.jpg');
    expect(Manipulador.__contexto.resize).toHaveBeenCalledWith({ width: ANCHO_MAXIMO });
    expect(f).toEqual(expect.objectContaining({ uri: 'file:///reducida.jpg', nombre: 'evidencia.jpg', tipo: 'image/jpeg' }));
  });

  test('una foto pequeña de la galería no se agranda', async () => {
    await obtenerFoto('galeria');
    expect(ImagePicker.requestMediaLibraryPermissionsAsync).toHaveBeenCalled();
    expect(ImagePicker.launchImageLibraryAsync).toHaveBeenCalled();
    expect(Manipulador.__contexto.resize).not.toHaveBeenCalled();
  });

  test('sin permiso de cámara: mensaje para activarlo en ajustes', async () => {
    ImagePicker.requestCameraPermissionsAsync.mockResolvedValueOnce({ granted: false });
    await expect(obtenerFoto('camara')).rejects.toMatchObject({ codigo: 'permiso', message: expect.stringMatching(/cámara/) });
    expect(ImagePicker.launchCameraAsync).not.toHaveBeenCalled();
  });

  test('sin permiso de galería', async () => {
    ImagePicker.requestMediaLibraryPermissionsAsync.mockResolvedValueOnce({ granted: false });
    await expect(obtenerFoto('galeria')).rejects.toMatchObject({ codigo: 'permiso', message: expect.stringMatching(/fotos/) });
  });

  test('si la persona cancela devuelve null', async () => {
    ImagePicker.launchCameraAsync.mockResolvedValueOnce({ canceled: true, assets: null });
    await expect(obtenerFoto('camara')).resolves.toBeNull();
    expect(Manipulador.ImageManipulator.manipulate).not.toHaveBeenCalled();
  });

  test.each([
    [4000, 1600],
    [1601, 1600],
    [1600, null],
    [800, null],
    [undefined, null],
  ])('anchoReducido(%s) = %s', (entrada, esperado) => {
    expect(anchoReducido(entrada)).toBe(esperado);
  });
});

describe('formatos', () => {
  test('fechas en formato chileno', () => {
    expect(fecha('2026-12-05')).toBe('05-12-2026');
    expect(fecha('2026-12-14T11:52:03+00:00')).toBe('14-12-2026');
    expect(fecha(null)).toBe('—');
    expect(fechaHora(null)).toBe('—');
    expect(fechaHora('2026-12-14T11:52:03')).toBe('14-12-2026 11:52');
  });

  test('tamaños', () => {
    expect(tamano(500)).toBe('500 B');
    expect(tamano(512000)).toBe('500 KB');
    expect(tamano(2.5 * 1024 * 1024)).toBe('2,5 MB');
    expect(tamano(null)).toBe('');
  });

  test('textos', () => {
    expect(plural(1, 'foto', 'fotos')).toBe('1 foto');
    expect(plural(3, 'foto', 'fotos')).toBe('3 fotos');
    expect(primerNombre('Bruno Castillo Peña')).toBe('Bruno');
    expect(nombreEstado('EN_PROCESO')).toBe('En proceso');
    expect(nombreEstado('OTRO')).toBe('OTRO');
  });

  test('colores del TUBO de la web: pendiente y vencido rojo, en proceso ámbar, realizado verde', () => {
    expect(colorEstado('PENDIENTE')[0]).toBe('#B3261E');
    expect(colorEstado('EN_PROCESO')[0]).toBe('#9A5B00');
    expect(colorEstado('VENCIDO')[0]).toBe('#B3261E');
    expect(colorEstado('REALIZADO')[0]).toBe('#2E7D4F');
    expect(colorEstado('INGRESADO')[0]).toBe('#4F4F4F');
    expect(colorEstado('X')).toHaveLength(2);
  });

  test('tablet desde 768 px de ancho', () => {
    expect(esAncho(390)).toBe(false);
    expect(esAncho(767)).toBe(false);
    expect(esAncho(768)).toBe(true);
    expect(esAncho(1194)).toBe(true);
  });
});

describe('tasa de resolución (como el TUBO de la web)', () => {
  test.each([
    [{ total: 10, por_estado: { REALIZADO: 8 } }, 80, '#2E7D4F'],
    [{ total: 10, por_estado: { REALIZADO: 5 } }, 50, '#9A5B00'],
    [{ total: 25, por_estado: { REALIZADO: 12 } }, 48, '#9A5B00'],
    [{ total: 30, por_estado: { REALIZADO: 6 } }, 20, '#B3261E'],
    [{ total: 0, por_estado: {} }, 0, '#B3261E'],
  ])('%j → %i %%', (c, porcentaje, color) => {
    const t = tasaResolucion(c);
    expect(t.porcentaje).toBe(porcentaje);
    expect(t.colores[0]).toBe(color);
  });
});
