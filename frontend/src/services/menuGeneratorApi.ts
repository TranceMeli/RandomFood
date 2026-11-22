import { isAxiosError } from 'axios'
import type { CourseType } from '@/types'
import type { GeneratedMenu, GenerationFailure, GeneratorSettings } from '@/utils/menuGenerator'
import { api } from './api'
import { toDish, type ApiMenuItem } from './catalogApi'

interface ApiMenu {
  restaurant: string
  total: string
  slots: { course: CourseType; locked: boolean; dish: ApiMenuItem }[]
  issues: string[]
}

export interface MenuResponse {
  menu: GeneratedMenu
  issues: string[]
}

const settingsBody = (s: GeneratorSettings) => ({
  cuisine: s.cuisineId,
  diet: s.diet,
  course_count: s.courseCount,
  max_budget: String(s.maxBudget),
  excluded_allergens: s.excludedAllergens,
  excluded_dishes: s.excludedDishIds.map(Number),
})

const menuBody = (m: GeneratedMenu) => ({
  restaurant: m.restaurantId,
  slots: m.slots.map((s) => ({ course: s.course, dish: Number(s.dish.id), locked: s.locked })),
})

const toMenu = (m: ApiMenu): GeneratedMenu => ({
  restaurantId: m.restaurant,
  slots: m.slots.map((s) => ({ course: s.course, locked: s.locked, dish: toDish(s.dish) })),
})

const toResponse = (m: ApiMenu): MenuResponse => ({ menu: toMenu(m), issues: m.issues })

/** Neues Menü; mit `current` bleiben gesperrte Gänge erhalten. */
export async function generate(settings: GeneratorSettings, current: GeneratedMenu | null): Promise<MenuResponse> {
  const { data } = await api.post<ApiMenu>('/menu-generator/generate/', {
    settings: settingsBody(settings),
    menu: current ? menuBody(current) : null,
  })
  return toResponse(data)
}

export async function swap(settings: GeneratorSettings, menu: GeneratedMenu, course: CourseType): Promise<MenuResponse> {
  const { data } = await api.post<ApiMenu>('/menu-generator/swap/', {
    settings: settingsBody(settings),
    menu: menuBody(menu),
    course,
  })
  return toResponse(data)
}

export async function validate(settings: GeneratorSettings, menu: GeneratedMenu): Promise<string[]> {
  const { data } = await api.post<{ issues: string[] }>('/menu-generator/validate/', {
    settings: settingsBody(settings),
    menu: menuBody(menu),
  })
  return data.issues
}

export async function fetchSuggestions(count = 3): Promise<{ cuisineId: string; menu: GeneratedMenu }[]> {
  const { data } = await api.get<{ cuisine: string; menu: ApiMenu }[]>('/menu-generator/suggestions/', { params: { count } })
  return data.map((s) => ({ cuisineId: s.cuisine, menu: toMenu(s.menu) }))
}

export async function saveMenu(menu: GeneratedMenu, name: string, settings: GeneratorSettings): Promise<void> {
  await api.post('/saved-menus/', { name, menu: menuBody(menu), settings: settingsBody(settings) })
}

/** Übersetzt einen Fehler in die Anzeige: 422 trägt die Erklärung des Generators, alles andere ist technisch. */
export function toFailure(error: unknown): GenerationFailure {
  if (isAxiosError(error) && error.response?.status === 422) {
    const d = error.response.data as Partial<GenerationFailure>
    return { reason: d.reason ?? 'unknown', message: d.message ?? 'Kein passendes Menü gefunden.', suggestions: d.suggestions ?? [] }
  }
  if (isAxiosError(error) && error.response?.status === 429) {
    return { reason: 'throttled', message: 'Zu viele Anfragen in kurzer Zeit.', suggestions: ['Warte einen Moment und versuche es erneut.'] }
  }
  return {
    reason: 'error',
    message: isAxiosError(error) && !error.response ? 'Der Server ist nicht erreichbar.' : 'Das Menü konnte nicht erstellt werden.',
    suggestions: ['Versuche es in einem Moment erneut.'],
  }
}

export interface SavedMenu {
  id: number
  name: string
  createdAt: string
  restaurantId: string
  total: number
  items: { course: CourseType; name: string; price: number; dishId: string | null }[]
}

export async function listSavedMenus(): Promise<SavedMenu[]> {
  const { data } = await api.get<
    { id: number; name: string; created_at: string; restaurant: string; total: string; items: { course: CourseType; name: string; price: string; dish: number | null }[] }[]
  >('/saved-menus/')
  return data.map((m) => ({
    id: m.id,
    name: m.name,
    createdAt: m.created_at,
    restaurantId: m.restaurant,
    total: Number(m.total),
    items: m.items.map((i) => ({ course: i.course, name: i.name, price: Number(i.price), dishId: i.dish === null ? null : String(i.dish) })),
  }))
}

export async function deleteSavedMenu(id: number): Promise<void> {
  await api.delete(`/saved-menus/${id}/`)
}
