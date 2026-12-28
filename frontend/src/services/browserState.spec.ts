import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from './api'
import { getBrowserState, loadBrowserState, saveBrowserState, seedBrowserState } from './browserState'

vi.mock('./api', () => ({
  api: { get: vi.fn(), put: vi.fn() },
  apiBaseUrl: 'http://api.test',
  ensureCsrfToken: vi.fn().mockResolvedValue('tok'),
  peekCsrfToken: vi.fn().mockReturnValue('tok'),
}))

describe('Browser-Zustand in der Server-Session', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.mocked(api.get).mockReset()
    vi.mocked(api.put).mockReset().mockResolvedValue({ data: {} })
    seedBrowserState({})
  })
  afterEach(() => vi.useRealTimers())

  it('lädt den Zustand vom Server', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { favorites: ['1'] } })
    await loadBrowserState()
    expect(getBrowserState('favorites')).toEqual(['1'])
  })

  it('bündelt schnelle Änderungen zu einer Anfrage', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })
    await loadBrowserState()
    saveBrowserState({ cart: [{ key: 'a' }] })
    saveBrowserState({ favorites: ['2'] })
    await vi.advanceTimersByTimeAsync(400)
    expect(api.put).toHaveBeenCalledTimes(1)
    expect(api.put).toHaveBeenCalledWith('/session/state/', { cart: [{ key: 'a' }], favorites: ['2'] })
  })

  it('speichert nichts, wenn der Server beim Start nicht erreichbar war, behält aber den Zustand im Speicher', async () => {
    vi.mocked(api.get).mockRejectedValue(new Error('offline'))
    await loadBrowserState()
    saveBrowserState({ favorites: ['3'] })
    await vi.advanceTimersByTimeAsync(400)
    expect(api.put).not.toHaveBeenCalled()
    expect(getBrowserState('favorites')).toEqual(['3'])
  })

  it('sendet Offenes sofort, wenn die Seite verlassen wird', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })
    await loadBrowserState()
    const send = vi.fn().mockResolvedValue({})
    vi.stubGlobal('fetch', send)
    saveBrowserState({ cart: [{ key: 'a' }] })
    window.dispatchEvent(new Event('pagehide'))
    expect(send).toHaveBeenCalledWith(
      'http://api.test/session/state/',
      expect.objectContaining({ method: 'PUT', keepalive: true, headers: expect.objectContaining({ 'X-CSRFToken': 'tok' }) }),
    )
    await vi.advanceTimersByTimeAsync(400)
    expect(api.put).not.toHaveBeenCalled() // nichts doppelt senden
    vi.unstubAllGlobals()
  })

  it('übersteht Fehler beim Speichern', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })
    await loadBrowserState()
    vi.mocked(api.put).mockRejectedValue(new Error('500'))
    saveBrowserState({ favorites: ['4'] })
    await vi.advanceTimersByTimeAsync(400)
    expect(getBrowserState('favorites')).toEqual(['4'])
  })

  it('nutzt weder localStorage noch sessionStorage', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })
    await loadBrowserState()
    saveBrowserState({ cart: [{ key: 'a' }] })
    await vi.advanceTimersByTimeAsync(400)
    expect(localStorage.length + sessionStorage.length).toBe(0)
  })
})
