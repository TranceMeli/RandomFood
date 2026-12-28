import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as favoritesApi from '@/services/favoritesApi'
import { useAuthStore } from './auth'

const STORAGE_KEY = 'randomfood:favorites'

const loadLocal = (): string[] => {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    return Array.isArray(parsed) ? parsed.filter((v): v is string => typeof v === 'string') : []
  } catch {
    return []
  }
}

const saveLocal = (ids: string[]): void => {
  try {
    if (ids.length) localStorage.setItem(STORAGE_KEY, JSON.stringify(ids))
    else localStorage.removeItem(STORAGE_KEY)
  } catch {
    // Speicher nicht verfügbar: Favoriten gelten dann nur für diese Sitzung.
  }
}

/**
 * Favorisierte Gerichte. Gäste speichern lokal im Browser, angemeldete Benutzer auf dem Server.
 * Beim Login werden lokale Favoriten in das Konto übernommen.
 */
export const useFavoritesStore = defineStore('favorites', () => {
  const dishIds = ref<string[]>(loadLocal())

  const isFavorite = (id: string): boolean => dishIds.value.includes(id)

  async function toggle(id: string): Promise<void> {
    const wasFavorite = isFavorite(id)
    const previous = dishIds.value
    dishIds.value = wasFavorite ? previous.filter((d) => d !== id) : [...previous, id]

    if (!useAuthStore().isLoggedIn) {
      saveLocal(dishIds.value)
      return
    }
    try {
      await (wasFavorite ? favoritesApi.removeFavorite(id) : favoritesApi.addFavorite(id))
    } catch {
      dishIds.value = previous // Rückgängig machen, wenn der Server ablehnt
    }
  }

  /** Nach Login/Start mit Token: lokale Favoriten ins Konto übernehmen und Serverstand laden. */
  async function onLogin(): Promise<void> {
    try {
      const local = loadLocal()
      dishIds.value = local.length ? await favoritesApi.syncFavorites(local) : await favoritesApi.fetchFavorites()
      saveLocal([])
    } catch {
      // Offline o. Ä.: lokale Favoriten bleiben unverändert erhalten.
    }
  }

  function onLogout(): void {
    dishIds.value = []
  }

  return { dishIds, isFavorite, toggle, onLogin, onLogout }
})
