import { api } from './api'

const toIds = (data: { dishes: number[] }): string[] => data.dishes.map(String)

export const fetchFavorites = async (): Promise<string[]> => toIds((await api.get<{ dishes: number[] }>('/favorites/')).data)

export const addFavorite = async (dishId: string): Promise<void> => {
  await api.post('/favorites/', { dish: Number(dishId) })
}

export const removeFavorite = async (dishId: string): Promise<void> => {
  await api.delete(`/favorites/${Number(dishId)}/`)
}

/** Übernimmt lokal gemerkte Favoriten und liefert die vollständige Serverliste zurück. */
export const syncFavorites = async (dishIds: string[]): Promise<string[]> =>
  toIds((await api.post<{ dishes: number[] }>('/favorites/sync/', { dishes: dishIds.map(Number) })).data)
