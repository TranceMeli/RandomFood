import type { Catalog, Cuisine, Dish, Restaurant } from '@/types'
import { cuisines } from './cuisines'
import { dishes } from './dishes'
import { restaurants } from './restaurants'

export { cuisines, dishes, restaurants }

export const catalog: Catalog = { restaurants, dishes }

export const getRestaurant = (id: string): Restaurant | undefined => restaurants.find((r) => r.id === id)
export const getCuisine = (id: string): Cuisine | undefined => cuisines.find((c) => c.id === id)
export const getDish = (id: string): Dish | undefined => dishes.find((d) => d.id === id)
export const getDishesOf = (restaurantId: string): Dish[] => dishes.filter((d) => d.restaurantId === restaurantId)
