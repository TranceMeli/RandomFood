import type { User } from '@/types'
import { api } from './api'

export interface RegisterPayload {
  username: string
  email: string
  password: string
  first_name?: string
}

export const login = async (identifier: string, password: string) =>
  (await api.post<{ access: string; refresh: string }>('/auth/token/', { username: identifier, password })).data

export const register = async (payload: RegisterPayload) => (await api.post<User>('/auth/register/', payload)).data

export const fetchMe = async () => (await api.get<User>('/auth/me/')).data

export const updateMe = async (patch: Partial<Pick<User, 'first_name' | 'last_name' | 'phone' | 'email'>>) =>
  (await api.patch<User>('/auth/me/', patch)).data
