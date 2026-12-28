// Startet ein frisches Backend nur für die E2E-Tests: eigene Datenbank in einem Temp-Ordner,
// Demo-Daten, und alle Restaurants rund um die Uhr geöffnet, damit die Tests nicht von der
// Uhrzeit abhängen.
import { spawn, spawnSync } from 'node:child_process'
import { existsSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

const backend = resolve(import.meta.dirname, '../../backend')
const venvPython = join(backend, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
const python = existsSync(venvPython) ? venvPython : 'python'
const port = process.env.E2E_BACKEND_PORT ?? '8866'
const dataDir = join(tmpdir(), 'randomfood-e2e')

rmSync(dataDir, { recursive: true, force: true })
const env = {
  ...process.env,
  DATA_DIR: dataDir,
  DJANGO_DEBUG: 'true',
  // Schnelles Passwort-Hashing und lockere Rate-Limits, nur für diesen Test-Server (siehe backend/config/settings.py)
  DJANGO_E2E_MODE: 'true',
  CORS_ALLOWED_ORIGINS: process.env.E2E_FRONTEND_ORIGIN ?? 'http://localhost:5288',
  DEMO_PASSWORD: 'demo-pass-1234',
}

function manage(...args) {
  const result = spawnSync(python, ['manage.py', ...args], { cwd: backend, env, stdio: 'inherit' })
  if (result.status !== 0) process.exit(result.status ?? 1)
}

manage('migrate', '--noinput')
manage('seed_demo')
manage(
  'shell',
  '-c',
  [
    'from datetime import time',
    'from restaurants.models import OpeningHours, Restaurant',
    'OpeningHours.objects.all().delete()',
    'OpeningHours.objects.bulk_create([OpeningHours(restaurant=r, weekday=d, opens=time(0, 0), closes=time(23, 59)) for r in Restaurant.objects.all() for d in range(7)])',
  ].join('\n'),
)

const server = spawn(python, ['manage.py', 'runserver', `127.0.0.1:${port}`, '--noreload'], {
  cwd: backend,
  env,
  stdio: 'inherit',
})
server.on('exit', (code) => process.exit(code ?? 0))
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => server.kill())
