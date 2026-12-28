import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getBrowserState, saveBrowserState } from '@/services/browserState'
import * as favoritesApi from '@/services/favoritesApi'
import { useAuthStore } from './auth'

const loadLocal = (): string[] => {
  try {
    const parsed: unknown = getBrowserState('favorites') ?? []
    return Array.isArray(parsed) ? parsed.filter((v): v is string => typeof v === 'string') : []
  } catch {
    return []
  }
}

const saveLocal = (ids: string[]): void => {
  saveBrowserState({ favorites: ids })
}

/**
 * Favorisierte Gerichte. Gäste speichern in der Server-Session, angemeldete Benutzer auf dem Server.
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
