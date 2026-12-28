import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, hasSessionHint, resetCsrfToken, setAuthLostHandler } from './api'

type Handler = (config: InternalAxiosRequestConfig, calls: number) => { status: number; data?: unknown }

/** Ersetzt das Netzwerk: Jede Anfrage geht an `handler`, und 4xx/5xx werden wie bei Axios abgelehnt. */
function fakeServer(handler: Handler) {
  const seen: InternalAxiosRequestConfig[] = []
  api.defaults.adapter = async (config) => {
    seen.push(config)
    const { status, data = {} } = handler(config, seen.length)
    const response = { data, status, statusText: '', headers: {}, config }
    if (status >= 400) throw new AxiosError('fehler', 'ERR_BAD_REQUEST', config, null, response)
    return response
  }
  return seen
}

const setSession = (on: boolean) => {
  document.cookie = on ? 'rf_session=1; path=/' : 'rf_session=; Max-Age=0; path=/'
}

describe('API-Client (Anmeldung per Cookie)', () => {
  let csrfFetch: ReturnType<typeof vi.spyOn>

  beforeEach(() => {
    setSession(false)
    resetCsrfToken()
    setAuthLostHandler(() => {})
    csrfFetch = vi.spyOn(axios, 'get').mockResolvedValue({ data: { csrfToken: 'csrf-1' } })
  })
  afterEach(() => vi.restoreAllMocks())

  it('schickt Cookies mit und legt keine Tokens im Browser-Speicher ab', async () => {
    fakeServer(() => ({ status: 200 }))
    expect(api.defaults.withCredentials).toBe(true)
    await api.get('/health/')
    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
  })

  it('braucht für lesende Anfragen kein CSRF-Token', async () => {
    const seen = fakeServer(() => ({ status: 200 }))
    await api.get('/restaurants/')
    expect(seen[0]?.headers.get('X-CSRFToken')).toBeFalsy()
    expect(csrfFetch).not.toHaveBeenCalled()
  })

  it('holt für ändernde Anfragen einmal ein CSRF-Token und sendet es im Header', async () => {
    const seen = fakeServer(() => ({ status: 200 }))
    await api.post('/orders/', {})
    await api.patch('/auth/me/', {})
    expect(csrfFetch).toHaveBeenCalledTimes(1)
    expect(seen.map((c) => c.headers.get('X-CSRFToken'))).toEqual(['csrf-1', 'csrf-1'])
  })

  it('holt bei einem abgelehnten CSRF-Token ein neues und wiederholt einmal', async () => {
    csrfFetch.mockResolvedValueOnce({ data: { csrfToken: 'alt' } }).mockResolvedValueOnce({ data: { csrfToken: 'neu' } })
    const seen = fakeServer((config) => (config.headers.get('X-CSRFToken') === 'neu' ? { status: 200 } : { status: 403, data: { detail: 'CSRF-Prüfung fehlgeschlagen' } }))
    await api.post('/orders/', {})
    expect(seen.map((c) => c.headers.get('X-CSRFToken'))).toEqual(['alt', 'neu'])
  })

  it('erkennt über das Hinweis-Cookie, ob eine Sitzung läuft', () => {
    expect(hasSessionHint()).toBe(false)
    setSession(true)
    expect(hasSessionHint()).toBe(true)
  })

  it('erneuert bei 401 die Sitzung einmal und wiederholt die Anfrage', async () => {
    setSession(true)
    let refreshed = false
    const seen = fakeServer((config) => {
      if (config.url === '/auth/token/refresh/') {
        refreshed = true
        return { status: 200 }
      }
      return refreshed ? { status: 200, data: { ok: true } } : { status: 401 }
    })

    const response = await api.get('/orders/')

    expect(response.data).toEqual({ ok: true })
    expect(seen.map((c) => c.url)).toEqual(['/orders/', '/auth/token/refresh/', '/orders/'])
  })

  it('teilt sich bei mehreren gleichzeitigen 401 eine einzige Erneuerung', async () => {
    setSession(true)
    let refreshed = false
    const seen = fakeServer((config) => {
      if (config.url === '/auth/token/refresh/') {
        refreshed = true
        return { status: 200 }
      }
      return refreshed ? { status: 200 } : { status: 401 }
    })

    await Promise.all([api.get('/a/'), api.get('/b/'), api.get('/c/')])

    expect(seen.filter((c) => c.url === '/auth/token/refresh/')).toHaveLength(1)
  })

  it('meldet ab, wenn die Erneuerung fehlschlägt', async () => {
    setSession(true)
    const lost = vi.fn()
    setAuthLostHandler(lost)
    fakeServer(() => ({ status: 401 }))

    await expect(api.get('/orders/')).rejects.toBeTruthy()

    expect(lost).toHaveBeenCalledTimes(1)
  })

  it('versucht ohne Sitzung gar nicht erst, zu erneuern', async () => {
    const lost = vi.fn()
    setAuthLostHandler(lost)
    const seen = fakeServer(() => ({ status: 401 }))

    await expect(api.get('/orders/')).rejects.toBeTruthy()

    expect(seen).toHaveLength(1)
    expect(lost).not.toHaveBeenCalled()
  })

  it('wiederholt eine Anfrage nur einmal, auch wenn sie danach wieder 401 liefert', async () => {
    setSession(true)
    const seen = fakeServer((config) => (config.url === '/auth/token/refresh/' ? { status: 200 } : { status: 401 }))

    await expect(api.get('/orders/')).rejects.toBeTruthy()

    expect(seen.map((c) => c.url)).toEqual(['/orders/', '/auth/token/refresh/', '/orders/'])
  })

  it('erneuert nicht bei fehlgeschlagener Anmeldung (falsches Passwort)', async () => {
    setSession(true)
    const seen = fakeServer(() => ({ status: 401 }))

    await expect(api.post('/auth/token/', {})).rejects.toBeTruthy()

    expect(seen.map((c) => c.url)).toEqual(['/auth/token/'])
  })

  it('reicht andere Fehler (z. B. 500) unverändert weiter', async () => {
    setSession(true)
    const seen = fakeServer(() => ({ status: 500 }))
    await expect(api.get('/orders/')).rejects.toMatchObject({ response: { status: 500 } })
    expect(seen).toHaveLength(1)
  })
})
