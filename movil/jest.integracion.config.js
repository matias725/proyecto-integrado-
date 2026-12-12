/**
 * Pruebas de integración: el cliente de la app contra la API real de Django (no simulada).
 * Se ejecutan con scripts/probar_contra_api.sh, que levanta un servidor local con datos de demostración.
 * También sirven contra AWS: SGR_API_PRUEBAS=https://3.211.71.204/api/v1 SGR_CLAVE_PRUEBAS=… (¡modifica datos!).
 */
module.exports = {
  preset: 'jest-expo/node',
  testMatch: ['<rootDir>/__tests__/integracion/**/*.test.js'],
  setupFiles: ['<rootDir>/pruebas-utiles/integracion.setup.js'],
  testTimeout: 30000,
  // jest-expo/node resuelve los *.web.js (usan window.sessionStorage y fetch de blobs): se usan los del teléfono
  moduleNameMapper: {
    '^\\./almacen$': '<rootDir>/src/api/almacen.js',
    '^\\./archivo$': '<rootDir>/src/api/archivo.js',
  },
};
