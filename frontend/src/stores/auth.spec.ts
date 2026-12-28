import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as authApi from '@/services/authApi'
import type { User } from '@/types'
import { useAuthStore } from './auth'

vi.mock('@/services/authApi')
vi.mock('./favorites', () => ({ useFavoritesStore: () => ({ onLogin: vi.fn(), onLogout: vi.fn() }) }))
vi.mock('./deliveryAddress', () => ({ useDeliveryAddressStore: () => ({ adoptDefault: vi.fn() }) }))

const anna = { id: 1, username: 'anna', email: 'anna@example.com', first_name: '', last_name: '', phone: '', role: 'customer' } as unknown as User

describe('Auth-Store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    document.cookie = 'rf_session=; Max-Age=0; path=/'
    vi.resetAllMocks()
  })

  it('meldet an und übernimmt das Profil, ohne Tokens im Browser zu speichern', async () => {
    vi.mocked(authApi.login).mockResolvedValue(anna)
    const auth = useAuthStore()

    await auth.login('anna', 'geheim')

    expect(auth.isLoggedIn).toBe(true)
    expect(auth.displayName).toBe('anna')
    expect(authApi.fetchMe).not.toHaveBeenCalled() // das Profil kommt schon mit der Anmeldung
    expect(localStorage.length).toBe(0) // keine Tokens im Browser-Speicher
  })

  it('bleibt bei falschem Passwort abgemeldet', async () => {
    vi.mocked(authApi.login).mockRejectedValue(new Error('401'))
    const auth = useAuthStore()

    await expect(auth.login('anna', 'falsch')).rejects.toThrow()

    expect(auth.isLoggedIn).toBe(false)
  })

  it('meldet nach der Registrierung automatisch an', async () => {
    vi.mocked(authApi.register).mockResolvedValue(undefined as never)
    vi.mocked(authApi.login).mockResolvedValue(anna)
    const auth = useAuthStore()

    await auth.register({ username: 'anna', email: 'anna@example.com', password: 'geheim-123' })

    expect(auth.isLoggedIn).toBe(true)
    expect(authApi.login).toHaveBeenCalledWith('anna', 'geheim-123')
  })

  it('stellt die Anmeldung beim Start wieder her, wenn eine Sitzung läuft', async () => {
    document.cookie = 'rf_session=1; path=/'
    vi.mocked(authApi.fetchMe).mockResolvedValue(anna)
    const auth = useAuthStore()
    await auth.restore()
    expect(auth.user?.username).toBe('anna')
  })

  it('räumt auf, wenn die Sitzung nicht mehr gilt', async () => {
    document.cookie = 'rf_session=1; path=/'
    vi.mocked(authApi.fetchMe).mockRejectedValue(new Error('401'))
    const auth = useAuthStore()
    await auth.restore()
    expect(auth.isLoggedIn).toBe(false)
  })

  it('fragt beim Start ohne Sitzung den Server nicht', async () => {
    const auth = useAuthStore()
    await auth.restore()
    expect(authApi.fetchMe).not.toHaveBeenCalled()
  })

  it('meldet ab, löscht den Zustand und informiert den Server', async () => {
    vi.mocked(authApi.login).mockResolvedValue(anna)
    vi.mocked(authApi.logout).mockResolvedValue(undefined)
    const auth = useAuthStore()
    await auth.login('anna', 'geheim')
    await auth.logout()
    expect(auth.isLoggedIn).toBe(false)
    expect(authApi.logout).toHaveBeenCalledTimes(1)
  })

  it('ist auch abgemeldet, wenn der Server beim Abmelden nicht antwortet', async () => {
    vi.mocked(authApi.login).mockResolvedValue(anna)
    vi.mocked(authApi.logout).mockRejectedValue(new Error('offline'))
    const auth = useAuthStore()
    await auth.login('anna', 'geheim')
    await auth.logout()
    expect(auth.isLoggedIn).toBe(false)
  })
})
