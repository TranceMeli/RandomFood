import type { AllergenId, CourseType, DishDiet, OrderStatus } from '@/types'
import { api } from './api'

export interface HoursEntry {
  weekday: number
  opens: string | null
  closes: string | null
}

export interface ManagedRestaurant {
  id: string
  name: string
  description: string
  address: string
  phone: string
  cuisines: string[]
  owner: number | null
  ownerName: string | null
  deliveryFee: number
  minOrder: number
  etaMin: number
  etaMax: number
  isActive: boolean
  hours: HoursEntry[]
}

export interface ManagedOption {
  id?: string
  name: string
  /** Aufschlag auf den Gerichtpreis. */
  price: number
  isDefault: boolean
}

export interface ManagedOptionGroup {
  id?: number
  name: string
  /** 0 = optional, ≥ 1 = Pflichtauswahl. */
  minSelect: number
  maxSelect: number
  options: ManagedOption[]
}

export interface ManagedDish {
  id: number
  restaurant: string
  name: string
  description: string
  price: number
  course: CourseType
  diet: DishDiet
  allergens: AllergenId[]
  allergenInfoComplete: boolean
  isAvailable: boolean
  isPopular: boolean
  optionGroups: ManagedOptionGroup[]
}

export interface ManagedUser {
  id: number
  username: string
  email: string
  firstName: string
  lastName: string
  role: 'customer' | 'restaurant' | 'admin'
  isActive: boolean
  dateJoined: string
}

export interface ManagedCuisine {
  id: string
  name: string
  emoji: string
  hue: number
  sortOrder: number
}

export interface ManagedCategory {
  id: CourseType
  name: string
  sortOrder: number
}

export interface Stats {
  ordersTotal: number
  ordersOpen: number
  ordersToday: number
  revenueTotal: number
  revenueToday: number
  ordersByStatus: Record<OrderStatus, number>
  restaurants: number
  menuItems: number
  usersTotal?: number
  usersByRole?: Record<string, number>
}

/* eslint-disable @typescript-eslint/no-explicit-any */
const toRestaurant = (r: any): ManagedRestaurant => ({
  id: r.id,
  name: r.name,
  description: r.description,
  address: r.address,
  phone: r.phone ?? '',
  cuisines: r.cuisines,
  owner: r.owner,
  ownerName: r.owner_name,
  deliveryFee: Number(r.delivery_fee),
  minOrder: Number(r.min_order),
  etaMin: r.eta_min,
  etaMax: r.eta_max,
  isActive: r.is_active,
  hours: r.hours,
})

const toDish = (d: any): ManagedDish => ({
  id: d.id,
  restaurant: d.restaurant,
  name: d.name,
  description: d.description,
  price: Number(d.price),
  course: d.course,
  diet: d.diet,
  allergens: d.allergens,
  allergenInfoComplete: d.allergen_info_complete,
  isAvailable: d.is_available,
  isPopular: d.is_popular,
  optionGroups: d.option_groups.map((g: any) => ({
    id: g.id,
    name: g.name,
    minSelect: g.min_select,
    maxSelect: g.max_select,
    options: g.options.map((o: any) => ({ id: o.id, name: o.name, price: Number(o.price), isDefault: o.is_default })),
  })),
})

const toUser = (u: any): ManagedUser => ({
  id: u.id,
  username: u.username,
  email: u.email,
  firstName: u.first_name,
  lastName: u.last_name,
  role: u.role,
  isActive: u.is_active,
  dateJoined: u.date_joined,
})

const toCuisine = (c: any): ManagedCuisine => ({ id: c.id, name: c.name, emoji: c.emoji, hue: c.hue, sortOrder: c.sort_order })
/* eslint-enable @typescript-eslint/no-explicit-any */

const money = (n: number) => n.toFixed(2)

const restaurantBody = (r: Partial<ManagedRestaurant>) => ({
  name: r.name,
  description: r.description,
  address: r.address,
  phone: r.phone,
  cuisines: r.cuisines,
  owner: r.owner,
  delivery_fee: r.deliveryFee === undefined ? undefined : money(r.deliveryFee),
  min_order: r.minOrder === undefined ? undefined : money(r.minOrder),
  eta_min: r.etaMin,
  eta_max: r.etaMax,
  is_active: r.isActive,
})

const dishBody = (d: Partial<ManagedDish>) => ({
  restaurant: d.restaurant,
  name: d.name,
  description: d.description,
  price: d.price === undefined ? undefined : money(d.price),
  course: d.course,
  diet: d.diet,
  allergens: d.allergens,
  allergen_info_complete: d.allergenInfoComplete,
  is_available: d.isAvailable,
  is_popular: d.isPopular,
  option_groups: d.optionGroups?.map((g) => ({
    name: g.name,
    min_select: g.minSelect,
    max_select: g.maxSelect,
    options: g.options.map((o) => ({ name: o.name, price: money(o.price), is_default: g.minSelect >= 1 && o.isDefault })),
  })),
})

export const listRestaurants = async () => (await api.get<unknown[]>('/manage/restaurants/')).data.map(toRestaurant)

export const updateRestaurant = async (slug: string, patch: Partial<ManagedRestaurant>) =>
  toRestaurant((await api.patch(`/manage/restaurants/${slug}/`, restaurantBody(patch))).data)

export const createRestaurant = async (r: Partial<ManagedRestaurant>) =>
  toRestaurant((await api.post('/manage/restaurants/', restaurantBody(r))).data)

export const deleteRestaurant = async (slug: string) => {
  await api.delete(`/manage/restaurants/${slug}/`)
}

export const saveHours = async (slug: string, hours: HoursEntry[]) =>
  toRestaurant((await api.put(`/manage/restaurants/${slug}/hours/`, hours)).data)

export const listDishes = async (restaurant?: string) =>
  (await api.get<unknown[]>('/manage/menu-items/', { params: restaurant ? { restaurant } : {} })).data.map(toDish)

export const createDish = async (d: Partial<ManagedDish>) => toDish((await api.post('/manage/menu-items/', dishBody(d))).data)

export const updateDish = async (id: number, patch: Partial<ManagedDish>) =>
  toDish((await api.patch(`/manage/menu-items/${id}/`, dishBody(patch))).data)

export const deleteDish = async (id: number) => {
  await api.delete(`/manage/menu-items/${id}/`)
}

export const listUsers = async (params: { q?: string; role?: string } = {}) =>
  (await api.get<unknown[]>('/manage/users/', { params })).data.map(toUser)

export const updateUser = async (id: number, patch: { role?: ManagedUser['role']; isActive?: boolean }) =>
  toUser((await api.patch(`/manage/users/${id}/`, { role: patch.role, is_active: patch.isActive })).data)

export const listCuisines = async () => (await api.get<unknown[]>('/manage/cuisines/')).data.map(toCuisine)

const cuisineBody = (c: Partial<ManagedCuisine>) => ({ name: c.name, emoji: c.emoji, hue: c.hue, sort_order: c.sortOrder })

export const createCuisine = async (c: Partial<ManagedCuisine>) => toCuisine((await api.post('/manage/cuisines/', cuisineBody(c))).data)

export const updateCuisine = async (id: string, c: Partial<ManagedCuisine>) =>
  toCuisine((await api.patch(`/manage/cuisines/${id}/`, cuisineBody(c))).data)

export const deleteCuisine = async (id: string) => {
  await api.delete(`/manage/cuisines/${id}/`)
}

export const listCategories = async (): Promise<ManagedCategory[]> =>
  (await api.get<{ id: CourseType; name: string; sort_order: number }[]>('/manage/categories/')).data.map((c) => ({
    id: c.id,
    name: c.name,
    sortOrder: c.sort_order,
  }))

export const updateCategory = async (id: string, patch: { name?: string; sortOrder?: number }) => {
  await api.patch(`/manage/categories/${id}/`, { name: patch.name, sort_order: patch.sortOrder })
}

export async function fetchStats(restaurant?: string): Promise<Stats> {
  const { data } = await api.get('/manage/stats/', { params: restaurant ? { restaurant } : {} })
  return {
    ordersTotal: data.orders_total,
    ordersOpen: data.orders_open,
    ordersToday: data.orders_today,
    revenueTotal: Number(data.revenue_total),
    revenueToday: Number(data.revenue_today),
    ordersByStatus: data.orders_by_status,
    restaurants: data.restaurants,
    menuItems: data.menu_items,
    usersTotal: data.users_total,
    usersByRole: data.users_by_role,
  }
}
