import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vitest/config'

// Im Docker-Container muss der Dev-Server auf 0.0.0.0 lauschen und Dateiänderungen
// per Polling erkennen (Windows-Bind-Mounts liefern keine Dateisystem-Events).
const inDocker = process.env.DOCKER === 'true'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    host: inDocker ? '0.0.0.0' : 'localhost',
    port: 5173,
    watch: inDocker ? { usePolling: true } : undefined,
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.spec.ts'],
  },
})
