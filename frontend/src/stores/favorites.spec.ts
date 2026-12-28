import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/services/favoritesApi'
import { useAuthStore } from './auth'
import { useFavoritesStore } from './favorites'

vi.mock('@/services/favoritesApi')

describe('favorites store', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.resetAllMocks()
    setActivePinia(createPinia())
  })

  it('speichert Favoriten von Gästen lokal und ruft die API nicht auf', async () => {
    const fav = useFavoritesStore()
    await fav.toggle('7')
    expect(fav.isFavorite('7')).toBe(true)
    expect(JSON.parse(localStorage.getItem('randomfood:favorites') ?? '[]')).toEqual(['7'])
    await fav.toggle('7')
    expect(fav.isFavorite('7')).toBe(false)
    expect(localStorage.getItem('randomfood:favorites')).toBeNull()
    expect(api.addFavorite).not.toHaveBeenCalled()
  })

  it('speichert für angemeldete Benutzer auf dem Server', async () => {
    useAuthStore().user = { id: 1, username: 'anna' } as never
    const fav = useFavoritesStore()
    await fav.toggle('3')
    expect(api.addFavorite).toHaveBeenCalledWith('3')
    await fav.toggle('3')
    expect(api.removeFavorite).toHaveBeenCalledWith('3')
    expect(localStorage.getItem('randomfood:favorites')).toBeNull()
  })

  it('macht die Änderung rückgängig, wenn der Server sie ablehnt', async () => {
    useAuthStore().user = { id: 1, username: 'anna' } as never
    vi.mocked(api.addFavorite).mockRejectedValue(new Error('abgelehnt'))
    const fav = useFavoritesStore()
    await fav.toggle('3')
    expect(fav.isFavorite('3')).toBe(false)
  })

  it('übernimmt lokale Favoriten beim Login ins Konto und leert den lokalen Speicher', async () => {
    localStorage.setItem('randomfood:favorites', JSON.stringify(['1', '2']))
    setActivePinia(createPinia())
    vi.mocked(api.syncFavorites).mockResolvedValue(['1', '2', '9'])
    const fav = useFavoritesStore()
    await fav.onLogin()
    expect(api.syncFavorites).toHaveBeenCalledWith(['1', '2'])
    expect(fav.dishIds).toEqual(['1', '2', '9'])
    expect(localStorage.getItem('randomfood:favorites')).toBeNull()
  })

  it('lädt ohne lokale Favoriten nur den Serverstand und leert sich beim Logout', async () => {
    vi.mocked(api.fetchFavorites).mockResolvedValue(['5'])
    const fav = useFavoritesStore()
    await fav.onLogin()
    expect(api.syncFavorites).not.toHaveBeenCalled()
    expect(fav.dishIds).toEqual(['5'])
    fav.onLogout()
    expect(fav.dishIds).toEqual([])
  })

  it('behält lokale Favoriten, wenn der Server beim Login nicht erreichbar ist', async () => {
    localStorage.setItem('randomfood:favorites', JSON.stringify(['1']))
    setActivePinia(createPinia())
    vi.mocked(api.syncFavorites).mockRejectedValue(new Error('offline'))
    const fav = useFavoritesStore()
    await fav.onLogin()
    expect(fav.dishIds).toEqual(['1'])
    expect(localStorage.getItem('randomfood:favorites')).not.toBeNull()
  })
})
