import js from '@eslint/js'
import pluginVue from 'eslint-plugin-vue'
import globals from 'globals'
import tseslint from 'typescript-eslint'

export default tseslint.config(
  { ignores: ['dist', 'node_modules', 'playwright-report', 'test-results'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...pluginVue.configs['flat/recommended'],
  {
    files: ['**/*.vue'],
    languageOptions: { parserOptions: { parser: tseslint.parser } },
  },
  { languageOptions: { globals: globals.browser } },
  { files: ['e2e/**/*.mjs', 'playwright.config.ts'], languageOptions: { globals: globals.node } },
  {
    // Kein Browser-Speicher: Zustand liegt in der Server-Session (services/browserState.ts), Zugangsdaten in httpOnly-Cookies.
    files: ['src/**/*.{ts,vue}'],
    ignores: ['src/**/*.spec.ts'],
    rules: {
      'no-restricted-globals': ['error', { name: 'localStorage', message: 'Kein localStorage: siehe services/browserState.ts.' }, { name: 'sessionStorage', message: 'Kein sessionStorage: siehe services/browserState.ts.' }],
      'no-restricted-properties': ['error', { object: 'window', property: 'localStorage', message: 'Kein localStorage.' }, { object: 'window', property: 'sessionStorage', message: 'Kein sessionStorage.' }],
    },
  },
  {
    // Reine Formatierungsregeln sind nicht Aufgabe von ESLint.
    rules: {
      'vue/singleline-html-element-content-newline': 'off',
      'vue/max-attributes-per-line': 'off',
      'vue/html-self-closing': 'off',
      'vue/html-indent': 'off',
      'vue/html-closing-bracket-newline': 'off',
    },
  },
)
