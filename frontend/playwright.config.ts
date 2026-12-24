import { defineConfig, devices } from '@playwright/test'

// Ungewöhnliche Ports, damit die Tests neben anderen Dev-Servern laufen; per Umgebungsvariable änderbar.
const frontendPort = Number(process.env.E2E_FRONTEND_PORT ?? 5288)
const backendPort = Number(process.env.E2E_BACKEND_PORT ?? 8866)
const baseURL = `http://localhost:${frontendPort}`

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.e2e.ts',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: { baseURL, trace: 'retain-on-failure', locale: 'de-DE', timezoneId: 'Europe/Berlin' },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] }, grepInvert: /@mobil/ },
    { name: 'mobil', use: { ...devices['Pixel 7'] }, grep: /@mobil/ },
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
      env: { VITE_API_URL: `http://127.0.0.1:${backendPort}/api/v1` },
    },
  ],
})
