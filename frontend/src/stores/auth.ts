import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as authApi from '@/services/authApi'
import { setAuthLostHandler } from '@/services/api'
import { tokens } from '@/services/tokens'
import type { User } from '@/types'
import { useDeliveryAddressStore } from './deliveryAddress'
import { useFavoritesStore } from './favorites'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const isLoggedIn = computed(() => user.value !== null)
  const displayName = computed(() => user.value?.first_name || user.value?.username || '')

  /** Beim Start: vorhandenen Token nutzen, um den Benutzer zu laden. */
  async function restore(): Promise<void> {
    if (!tokens.access && !tokens.refresh) return
    try {
      user.value = await authApi.fetchMe()
      void useFavoritesStore().onLogin()
      void useDeliveryAddressStore().adoptDefault()
    } catch {
      logout()
    }
  }

  async function login(identifier: string, password: string): Promise<void> {
    const { access, refresh } = await authApi.login(identifier, password)
    tokens.set(access, refresh)
    user.value = await authApi.fetchMe()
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

  function logout(): void {
    tokens.clear()
    user.value = null
    useFavoritesStore().onLogout()
  }

  // Läuft die Anmeldung endgültig ab (Refresh fehlgeschlagen), sauber abmelden.
  setAuthLostHandler(logout)

  return { user, isLoggedIn, displayName, restore, login, register, updateProfile, logout }
})
