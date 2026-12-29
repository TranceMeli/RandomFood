import { describe, expect, it } from 'vitest'
import { toDish, toRestaurant } from './catalogApi'

describe('API-Mapping', () => {
  it('wandelt Geldbeträge von Strings in Zahlen und snake_case in camelCase', () => {
    const dish = toDish({
      id: 7,
      restaurant: 'bella-italia',
      name: 'Pizza Margherita',
      description: '',
      price: '10.90',
      course: 'main',
      diet: 'vegetarian',
      allergens: ['gluten', 'milk'],
      allergen_info_complete: true,
      available: true,
      popular: true,
      option_groups: [
        {
          id: 3,
          name: 'Extras',
          required: false,
          min_select: 0,
          max_select: 2,
          options: [{ id: 'extra-cheese', name: 'Extra Käse', price: '1.50', is_default: false }],
        },
      ],
    })
    expect(dish).toMatchObject({ id: '7', restaurantId: 'bella-italia', price: 10.9, allergenInfoComplete: true })
    expect(dish.optionGroups).toEqual([
      { id: '3', name: 'Extras', required: false, minSelect: 0, maxSelect: 2, options: [{ id: 'extra-cheese', name: 'Extra Käse', price: 1.5, isDefault: false }] },
    ])
  })

  it('liefert eine leere Gruppenliste, wenn es keine Optionen gibt', () => {
    const dish = toDish({
      id: 1, restaurant: 'r', name: 'n', description: '', price: '5.00', course: 'starter', diet: 'vegan',
      allergens: [], allergen_info_complete: false, available: true, popular: false, option_groups: [],
    })
    expect(dish.optionGroups).toEqual([])
    expect(dish.allergenInfoComplete).toBe(false)
  })

  it('mappt Restaurants', () => {
    const r = toRestaurant({
      id: 'x', name: 'X', description: '', address: '', phone: '030 1', latitude: 52.52, longitude: 13.4, status: { is_open: false, open_until: null, next_open: 'Morgen ab 11:00' }, cuisine_ids: ['italian'], rating: 4.5, review_count: 10,
      delivery_fee: '2.49', min_order: '15.00', eta_min: 20, eta_max: 30, hours: [], hue: 1, emoji: '🍕',
    })
    expect(r).toMatchObject({ cuisineIds: ['italian'], deliveryFee: 2.49, minOrder: 15, reviewCount: 10, phone: '030 1' })
    expect(r.status).toEqual({ isOpen: false, openUntil: null, nextOpen: 'Morgen ab 11:00' })
  })
})
