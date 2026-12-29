import type { AllergenId, Catalog, CourseType, Cuisine, Dish, DishDiet, OpeningHours, OptionGroup, Restaurant } from '@/types'
import { api } from './api'

// Rohformate der API (snake_case, Geldbeträge als Strings).
interface ApiCuisine {
  id: string
  name: string
  emoji: string
  hue: number
}

interface ApiRestaurant {
  id: string
  name: string
  description: string
  address: string
  phone: string
  latitude: number | null
  longitude: number | null
  status: { is_open: boolean | null; open_until: string | null; next_open: string | null }
  cuisine_ids: string[]
  rating: number
  review_count: number
  delivery_fee: string
  min_order: string
  eta_min: number
  eta_max: number
  hours: OpeningHours[]
  hue: number
  emoji: string
}

export interface ApiMenuItem {
  id: number
  restaurant: string
  name: string
  description: string
  price: string
  course: CourseType
  diet: DishDiet
  allergens: AllergenId[]
  allergen_info_complete: boolean
  available: boolean
  popular: boolean
  option_groups: {
    id: number
    name: string
    required: boolean
    min_select: number
    max_select: number
    options: { id: string; name: string; price: string; is_default: boolean }[]
  }[]
}

export const toCuisine = (c: ApiCuisine): Cuisine => ({ id: c.id, name: c.name, emoji: c.emoji, hue: c.hue })

export const toRestaurant = (r: ApiRestaurant): Restaurant => ({
  id: r.id,
  name: r.name,
  description: r.description,
  address: r.address,
  phone: r.phone,
  latitude: r.latitude,
  longitude: r.longitude,
  status: { isOpen: r.status.is_open, openUntil: r.status.open_until, nextOpen: r.status.next_open },
  cuisineIds: r.cuisine_ids,
  rating: r.rating,
  reviewCount: r.review_count,
  deliveryFee: Number(r.delivery_fee),
  minOrder: Number(r.min_order),
  etaMin: r.eta_min,
  etaMax: r.eta_max,
  hours: r.hours,
  hue: r.hue,
  emoji: r.emoji,
})

export const toDish = (d: ApiMenuItem): Dish => ({
  id: String(d.id),
  restaurantId: d.restaurant,
  name: d.name,
  description: d.description,
  price: Number(d.price),
  course: d.course,
  diet: d.diet,
  allergens: d.allergens,
  allergenInfoComplete: d.allergen_info_complete,
  available: d.available,
  popular: d.popular,
  optionGroups: d.option_groups.map(
    (g): OptionGroup => ({
      id: String(g.id),
      name: g.name,
      required: g.required,
      minSelect: g.min_select,
      maxSelect: g.max_select,
      options: g.options.map((o) => ({ id: o.id, name: o.name, price: Number(o.price), isDefault: o.is_default })),
    }),
  ),
})

export async function fetchCatalog(): Promise<Catalog & { cuisines: Cuisine[] }> {
  const [cuisines, restaurants, dishes] = await Promise.all([
    api.get<ApiCuisine[]>('/cuisines/'),
    api.get<ApiRestaurant[]>('/restaurants/'),
    api.get<ApiMenuItem[]>('/menu-items/'),
  ])
  return {
    cuisines: cuisines.data.map(toCuisine),
    restaurants: restaurants.data.map(toRestaurant),
    dishes: dishes.data.map(toDish),
  }
}
