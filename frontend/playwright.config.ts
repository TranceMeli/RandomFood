import { defineConfig, devices } from '@playwright/test'

import { apiURL, backendPort, baseURL, frontendPort } from './e2e/env.ts'

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.e2e.ts',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  // „Bewegung reduzieren“ schaltet Animationen und die künstliche Wartezeit des Generators ab: schneller und stabiler.
  use: { baseURL, trace: 'retain-on-failure', locale: 'de-DE', timezoneId: 'Europe/Berlin', reducedMotion: 'reduce' },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] }, grepInvert: /@mobil/ },
    { name: 'mobil', use: { ...devices['Pixel 7'] }, grep: /@mobil/ },
    // Kernflüsse zusätzlich in Firefox und Safari-Engine (WebKit); die Vollprüfung läuft in Chromium.
    // Beide sind bei mehrstufigen Abläufen (Anmelden, Bestellen) langsamer, daher das größere Zeitlimit und ein Wiederholversuch.
    { name: 'firefox', timeout: 60_000, retries: 1, use: { ...devices['Desktop Firefox'] }, testMatch: /(checkout|generator|account|roles)\.e2e\.ts/ },
    { name: 'webkit', timeout: 120_000, retries: 1, use: { ...devices['Desktop Safari'] }, testMatch: /(checkout|generator|account|roles)\.e2e\.ts/ },
  ],
  webServer: [
    {
      command: 'node e2e/start-backend.mjs',
      url: `http://127.0.0.1:${backendPort}/api/v1/cuisines/`,
      timeout: 120_000,
      reuseExistingServer: false,
      env: { E2E_BACKEND_PORT: String(backendPort), E2E_FRONTEND_ORIGIN: baseURL },
    },
    {
      command: `npx vite --port ${frontendPort} --strictPort`,
      url: baseURL,
      timeout: 60_000,
      reuseExistingServer: false,
      env: { VITE_API_URL: apiURL },
    },
  ],
})
