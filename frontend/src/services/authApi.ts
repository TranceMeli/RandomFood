import type { User } from '@/types'
import { api } from './api'

export interface RegisterPayload {
  username: string
  email: string
  password: string
  first_name?: string
}

/** Meldet an; das Backend setzt die Cookies und liefert das Profil. */
export const login = async (identifier: string, password: string) =>
  (await api.post<User>('/auth/token/', { username: identifier, password })).data

/** Löscht die Cookies und sperrt den Refresh-Token auf dem Server. */
export const logout = async () => {
  await api.post('/auth/logout/')
}

export const register = async (payload: RegisterPayload) => (await api.post<User>('/auth/register/', payload)).data

export const fetchMe = async () => (await api.get<User>('/auth/me/')).data

export const updateMe = async (patch: Partial<Pick<User, 'first_name' | 'last_name' | 'phone' | 'email'>>) =>
  (await api.patch<User>('/auth/me/', patch)).data
