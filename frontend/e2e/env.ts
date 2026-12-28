// Ungewöhnliche Ports, damit die Tests neben anderen Dev-Servern laufen; per Umgebungsvariable änderbar.
export const frontendPort = Number(process.env.E2E_FRONTEND_PORT ?? 5288)
export const backendPort = Number(process.env.E2E_BACKEND_PORT ?? 8866)

export const baseURL = `http://localhost:${frontendPort}`
// Dieselbe Seite („localhost“) wie die App: Nur dann schickt der Browser die SameSite-Cookies mit.
export const apiURL = `http://localhost:${backendPort}/api/v1`
