import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as authApi from '@/services/authApi'
import { hasSessionHint, setAuthLostHandler } from '@/services/api'
import type { User } from '@/types'
import { useDeliveryAddressStore } from './deliveryAddress'
import { useFavoritesStore } from './favorites'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const isLoggedIn = computed(() => user.value !== null)
  const displayName = computed(() => user.value?.first_name || user.value?.username || '')

  /** Beim Start: Läuft eine Sitzung (Hinweis-Cookie), das Profil laden; die Tokens selbst sieht JavaScript nie. */
  async function restore(): Promise<void> {
    if (!hasSessionHint()) return
    try {
      user.value = await authApi.fetchMe()
      void useFavoritesStore().onLogin()
      void useDeliveryAddressStore().adoptDefault()
    } catch {
      forget()
    }
  }

  async function login(identifier: string, password: string): Promise<void> {
    user.value = await authApi.login(identifier, password)
    void useFavoritesStore().onLogin()
    void useDeliveryAddressStore().adoptDefault()
  }

  async function register(payload: authApi.RegisterPayload): Promise<void> {
    await authApi.register(payload)
    await login(payload.username, payload.password)
  }

  async function updateProfile(patch: Parameters<typeof authApi.updateMe>[0]): Promise<void> {
    user.value = await authApi.updateMe(patch)
  }

  /** Vergisst den Benutzer im Browser (Zustand und Favoriten), ohne den Server zu fragen. */
  function forget(): void {
    user.value = null
    useFavoritesStore().onLogout()
  }

  /**
   * Meldet ab: Der Server löscht die Cookies und sperrt den Refresh-Token. Erst danach wird die Oberfläche
   * abgemeldet, sonst könnte ein sofortiges Neuladen die Anfrage abbrechen und die Sitzung bliebe bestehen.
   */
  async function logout(): Promise<void> {
    try {
      await authApi.logout()
    } catch {
      // Server nicht erreichbar: Die Cookies laufen von selbst ab; angemeldet ist hier niemand mehr.
    } finally {
      forget()
    }
  }

  // Läuft die Anmeldung endgültig ab (Erneuern fehlgeschlagen), sauber abmelden.
  setAuthLostHandler(() => void logout())

  return { user, isLoggedIn, displayName, restore, login, register, updateProfile, logout }
})
