import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'
import { tokens } from './tokens'

/**
 * Zentrale Axios-Instanz. Alle API-Aufrufe laufen über diese Datei,
 * damit Basis-URL, Auth-Header und Token-Erneuerung an einer Stelle liegen.
 */
const baseURL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1'

// Ohne Zeitlimit bliebe die Oberfläche bei einem hängenden Server unbegrenzt im Ladezustand.
export const api = axios.create({ baseURL, timeout: 10_000 })

type Retriable = InternalAxiosRequestConfig & { _retried?: boolean }

let onAuthLost: () => void = () => {}
/** Der Auth-Store registriert hier, was bei endgültig abgelaufener Anmeldung passieren soll. */
export const setAuthLostHandler = (handler: () => void): void => {
  onAuthLost = handler
}

api.interceptors.request.use((config) => {
  const access = tokens.access
  if (access) config.headers.Authorization = `Bearer ${access}`
  return config
})

// Mehrere gleichzeitige 401er teilen sich eine einzige Refresh-Anfrage.
let refreshing: Promise<string> | null = null

const refreshAccessToken = (): Promise<string> => {
  const refresh = tokens.refresh
  if (!refresh) return Promise.reject(new Error('Kein Refresh-Token'))
  refreshing ??= axios
    .post<{ access: string; refresh?: string }>(`${baseURL}/auth/token/refresh/`, { refresh })
    .then(({ data }) => {
      tokens.set(data.access, data.refresh)
      return data.access
    })
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as Retriable | undefined
    const isAuthCall = original?.url?.includes('/auth/token')
    if (error.response?.status === 401 && original && !original._retried && !isAuthCall && tokens.refresh) {
      original._retried = true
      try {
        const access = await refreshAccessToken()
        original.headers.Authorization = `Bearer ${access}`
        return api(original)
      } catch {
        tokens.clear()
        onAuthLost()
      }
    }
    return Promise.reject(error)
  },
)

export interface HealthResponse {
  status: string
  service: string
}

export const getHealth = async (): Promise<HealthResponse> => (await api.get<HealthResponse>('/health/')).data
