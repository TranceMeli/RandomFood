import { api, apiBaseUrl, ensureCsrfToken, peekCsrfToken } from './api'

/**
 * Flüchtiger Zustand des Browsers (Warenkorb, Lieferadresse, Gast-Favoriten, Gast-Bestellschlüssel).
 *
 * Er liegt serverseitig in der Session und nicht im `localStorage`: Der Browser hält nur ein httpOnly-Cookie,
 * das Skripte nicht lesen können. Der Zustand wird einmal beim Start geladen (siehe `main.ts`) und liegt
 * danach im Speicher; Änderungen werden gebündelt zum Server geschickt.
 */
export interface BrowserState {
  cart?: unknown[]
  address?: { street: string; zip: string; city: string } | null
  favorites?: string[]
  guestOrders?: Record<string, string>
}

const SAVE_DELAY_MS = 300

let state: BrowserState = {}
let pending: BrowserState = {}
let enabled = false
let timer: ReturnType<typeof setTimeout> | undefined

export const getBrowserState = <K extends keyof BrowserState>(key: K): BrowserState[K] => state[key]

/** Lädt den Zustand vom Server. Ist der Server nicht erreichbar, startet die App leer und speichert nichts. */
export async function loadBrowserState(): Promise<void> {
  try {
    state = (await api.get<BrowserState>('/session/state/')).data
    enabled = true
    void ensureCsrfToken().catch(() => undefined) // vorab holen, damit auch Speichern beim Verlassen der Seite klappt
  } catch {
    state = {}
    enabled = false
  }
}

async function flush(): Promise<void> {
  const body = pending
  pending = {}
  try {
    await api.put('/session/state/', body)
  } catch {
    // Speichern ist best effort: Der Zustand bleibt für diese Seite im Speicher erhalten.
  }
}

/**
 * Beim Verlassen oder Neuladen der Seite wartet niemand auf die Verzögerung: Offenes sofort senden.
 * `keepalive` lässt den Browser die Anfrage auch nach dem Schließen der Seite zu Ende bringen.
 */
function flushOnLeave(): void {
  const token = peekCsrfToken()
  if (!enabled || !token || Object.keys(pending).length === 0) return
  const body = JSON.stringify(pending)
  pending = {}
  clearTimeout(timer)
  void fetch(`${apiBaseUrl}/session/state/`, {
    method: 'PUT',
    keepalive: true,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },
    body,
  }).catch(() => undefined)
}

if (typeof window !== 'undefined') {
  window.addEventListener('pagehide', flushOnLeave)
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') flushOnLeave()
  })
}

export function saveBrowserState(patch: BrowserState): void {
  state = { ...state, ...patch }
  if (!enabled) return
  pending = { ...pending, ...patch }
  clearTimeout(timer)
  timer = setTimeout(() => void flush(), SAVE_DELAY_MS)
}

/** Nur für Tests: setzt den Zustand ohne Server. */
export function seedBrowserState(next: BrowserState): void {
  state = next
  pending = {}
  enabled = false
}
