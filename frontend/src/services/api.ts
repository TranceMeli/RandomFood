import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

/**
 * Zentrale Axios-Instanz. Alle API-Aufrufe laufen über diese Datei, damit Basis-URL, CSRF-Header
 * und Erneuerung der Anmeldung an einer Stelle liegen.
 *
 * Die Tokens liegen in httpOnly-Cookies, die der Browser selbst mitschickt (`withCredentials`).
 * JavaScript sieht sie nie; ein eingeschleustes Skript kann sie also nicht stehlen.
 */
const baseURL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1'

// Ohne Zeitlimit bliebe die Oberfläche bei einem hängenden Server unbegrenzt im Ladezustand.
export const api = axios.create({ baseURL, timeout: 10_000, withCredentials: true })

type Retriable = InternalAxiosRequestConfig & { _retried?: boolean; _csrfRetried?: boolean }

let onAuthLost: () => void = () => {}
/** Der Auth-Store registriert hier, was bei endgültig abgelaufener Anmeldung passieren soll. */
export const setAuthLostHandler = (handler: () => void): void => {
  onAuthLost = handler
}

/** Lesbarer Hinweis ohne Geheimnis, den das Backend beim Anmelden setzt: lohnt es sich, das Profil zu laden? */
export const hasSessionHint = (): boolean => typeof document !== 'undefined' && /(?:^|;\s*)rf_session=1/.test(document.cookie)

// CSRF-Token nur im Arbeitsspeicher: Ändernde Anfragen müssen es im Header mitschicken, weil Cookies sonst
// von fremden Seiten aus mitgeschickt würden.
let csrfToken: string | null = null
let csrfPending: Promise<string> | null = null

const SAFE_METHODS = new Set(['get', 'head', 'options'])

const fetchCsrfToken = (): Promise<string> => {
  csrfPending ??= axios
    .get<{ csrfToken: string }>(`${baseURL}/auth/csrf/`, { withCredentials: true, timeout: 10_000 })
    .then(({ data }) => {
      csrfToken = data.csrfToken
      return data.csrfToken
    })
    .finally(() => {
      csrfPending = null
    })
  return csrfPending
}

api.interceptors.request.use(async (config) => {
  if (!SAFE_METHODS.has((config.method ?? 'get').toLowerCase())) {
    config.headers['X-CSRFToken'] = csrfToken ?? (await fetchCsrfToken())
  }
  return config
})

// Mehrere gleichzeitige 401er teilen sich eine einzige Erneuerung.
let refreshing: Promise<void> | null = null

const refreshSession = (): Promise<void> => {
  refreshing ??= api
    .post('/auth/token/refresh/')
    .then(() => undefined)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

const AUTH_PATHS = ['/auth/token', '/auth/logout', '/auth/csrf']

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as Retriable | undefined
    if (!original) return Promise.reject(error)
    const status = error.response?.status
    const isAuthCall = AUTH_PATHS.some((path) => original.url?.includes(path))

    // Das CSRF-Token passt nicht mehr (z. B. Cookies gelöscht): einmal neu holen und wiederholen.
    const detail = JSON.stringify(error.response?.data ?? '')
    if (status === 403 && detail.includes('CSRF') && !original._csrfRetried) {
      original._csrfRetried = true
      csrfToken = null
      return api(original)
    }

    if (status === 401 && !original._retried && !isAuthCall && hasSessionHint()) {
      original._retried = true
      try {
        await refreshSession()
        return api(original)
      } catch {
        onAuthLost()
      }
    }
    return Promise.reject(error)
  },
)

/** Basis-URL der API (für `fetch` mit `keepalive`, das Axios nicht kann). */
export const apiBaseUrl = baseURL

/** Holt (falls nötig) das CSRF-Token vorab und gibt es zurück. */
export const ensureCsrfToken = async (): Promise<string> => csrfToken ?? (await fetchCsrfToken())

/** Das bereits geladene CSRF-Token, ohne Netzwerkzugriff (für Aufrufe beim Verlassen der Seite). */
export const peekCsrfToken = (): string | null => csrfToken

/** Für Tests: vergisst das gemerkte CSRF-Token. */
export const resetCsrfToken = (): void => {
  csrfToken = null
}

export interface HealthResponse {
  status: string
  service: string
}

export const getHealth = async (): Promise<HealthResponse> => (await api.get<HealthResponse>('/health/')).data
