// https://docs.expo.dev/guides/using-eslint/
const { defineConfig } = require('eslint/config');
const expoConfig = require('eslint-config-expo/flat');
const globals = require('globals');

module.exports = defineConfig([
  expoConfig,
  {
    ignores: ['dist/*', 'coverage/*'],
  },
  {
    // pruebas y su soporte: globales de Jest y de Node
    files: ['__tests__/**/*.js', 'pruebas-utiles/**/*.js', 'jest.setup.js', 'jest.integracion.config.js'],
    languageOptions: { globals: { ...globals.jest, ...globals.node } },
  },
]);
