import { reactive } from 'vue'
import { fetchCatalog } from '@/services/catalogApi'
import type { Catalog, Cuisine, Dish, Restaurant } from '@/types'

/**
 * Zentraler, reaktiver Katalog aus der API (Küchen, Restaurants, Gerichte).
 * Die Arrays werden beim Laden in-place ersetzt, damit Importe stabil bleiben.
 */
export const catalog = reactive({
  cuisines: [] as Cuisine[],
  restaurants: [] as Restaurant[],
  dishes: [] as Dish[],
  status: 'idle' as 'idle' | 'loading' | 'ready' | 'error',
})

export const cuisines = catalog.cuisines
export const restaurants = catalog.restaurants
export const dishes = catalog.dishes

/**
 * Lädt den Katalog. Mit `silent` bleibt die Oberfläche unverändert (kein Ladezustand),
 * z. B. nach Änderungen im Dashboard, damit die öffentlichen Seiten aktuell sind.
 */
export async function loadCatalog(options: { silent?: boolean } = {}): Promise<void> {
  if (!options.silent) catalog.status = 'loading'
  try {
    const data = await fetchCatalog()
    catalog.cuisines.splice(0, catalog.cuisines.length, ...data.cuisines)
    catalog.restaurants.splice(0, catalog.restaurants.length, ...data.restaurants)
    catalog.dishes.splice(0, catalog.dishes.length, ...data.dishes)
    catalog.status = 'ready'
  } catch {
    if (!options.silent) catalog.status = 'error'
  }
}

export type { Catalog }

export const getRestaurant = (id: string): Restaurant | undefined => catalog.restaurants.find((r) => r.id === id)
export const getCuisine = (id: string): Cuisine | undefined => catalog.cuisines.find((c) => c.id === id)
export const getDish = (id: string): Dish | undefined => catalog.dishes.find((d) => d.id === id)
export const getDishesOf = (restaurantId: string): Dish[] => catalog.dishes.filter((d) => d.restaurantId === restaurantId)
