import { defineConfig, devices } from '@playwright/test'
import base from './playwright.config.ts'

// Eigene Konfiguration, damit `npm run test:e2e` die Screenshot-Aufnahme nicht mitlaufen lässt.
export default defineConfig({
  ...base,
  testMatch: '**/*.shots.ts',
  reporter: 'list',
  use: { ...base.use, locale: 'en-GB', viewport: { width: 1280, height: 800 } },
  projects: [{ name: 'screenshots', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } } }],
})
