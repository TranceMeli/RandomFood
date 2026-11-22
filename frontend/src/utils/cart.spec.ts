import { describe, expect, it } from 'vitest'
import type { CartLine, Dish } from '@/types'
import { cartLinesToApi, defaultSelection, dishToCartLine, selectedOptionIds, validateSelection } from './cart'

const salami: Dish = {
  id: '7',
  restaurantId: 'bella-italia',
  name: 'Pizza Salami',
  description: '',
  price: 11.9,
  course: 'main',
  diet: 'omnivore',
  allergens: ['gluten', 'milk'],
  allergenInfoComplete: true,
  available: true,
  optionGroups: [
    {
      id: '1',
      name: 'Größe',
      required: true,
      minSelect: 1,
      maxSelect: 1,
      options: [
        { id: 'klein', name: 'Klein (26 cm)', price: 0, isDefault: true },
        { id: 'gross', name: 'Groß (32 cm)', price: 3, isDefault: false },
      ],
    },
    {
      id: '2',
      name: 'Extras',
      required: false,
      minSelect: 0,
      maxSelect: 2,
      options: [
        { id: 'extra-cheese', name: 'Extra Käse', price: 1.5 },
        { id: 'buffalo', name: 'Büffelmozzarella', price: 2.5 },
      ],
    },
  ],
}

describe('Auswahl im Gerichtdetail', () => {
  it('wählt bei Pflichtgruppen die Standardoption vor, bei optionalen nichts', () => {
    expect(defaultSelection(salami)).toEqual({ '1': ['klein'], '2': [] })
  })

  it('erkennt fehlende Pflichtauswahl und zu viele Optionen', () => {
    expect(validateSelection(salami, { '1': ['klein'], '2': [] })).toEqual({})
    expect(validateSelection(salami, { '1': [], '2': [] })['1']).toContain('Größe')
    expect(validateSelection(salami, { '1': ['klein'], '2': ['extra-cheese', 'buffalo', 'x'] })['2']).toContain('Höchstens 2')
  })

  it('sammelt die gewählten Optionen über alle Gruppen', () => {
    expect(selectedOptionIds({ '1': ['gross'], '2': ['buffalo'] })).toEqual(['gross', 'buffalo'])
  })
})

describe('Warenkorb-Hilfen', () => {
  it('berechnet den Anzeigepreis mit Optionen aus mehreren Gruppen und merkt sich IDs', () => {
    const line = dishToCartLine(salami, ['gross', 'buffalo', 'extra-cheese', 'gibts-nicht'], 2)
    expect(line).toMatchObject({ dishId: '7', unitPrice: 18.9, quantity: 2, optionIds: ['gross', 'extra-cheese', 'buffalo'] })
  })

  it('Reihenfolge der Optionen ändert den Schlüssel nicht, Anmerkung und Optionen schon', () => {
    const a = dishToCartLine(salami, ['gross', 'buffalo'])
    const b = dishToCartLine(salami, ['buffalo', 'gross'])
    expect(a.key).toBe(b.key)
    expect(dishToCartLine(salami, ['gross'], 1, 'ohne Salami').key).not.toBe(dishToCartLine(salami, ['gross']).key)
    expect(dishToCartLine(salami, ['gross'], 1, ' Ohne Salami ').key).toBe(dishToCartLine(salami, ['gross'], 1, 'ohne salami').key)
    expect(dishToCartLine(salami, ['gross'], 1, '  ohne Salami ').note).toBe('ohne Salami')
  })

  it('schickt dem Server nur IDs, Optionen, Anmerkung und Mengen – keine Preise', () => {
    const menu: CartLine = {
      key: 'menu:1+2+3',
      restaurantId: 'bella-italia',
      kind: 'menu',
      name: '3-Gänge-Menü',
      unitPrice: 28.9,
      quantity: 2,
      optionIds: [],
      optionNames: [],
      note: '',
      menuDishIds: ['1', '2', '3'],
    }
    const body = cartLinesToApi([dishToCartLine(salami, ['gross', 'extra-cheese'], 1, 'knusprig'), menu])
    expect(body).toEqual([
      { type: 'dish', dish: 7, options: ['gross', 'extra-cheese'], quantity: 1, note: 'knusprig' },
      { type: 'menu', dishes: [1, 2, 3], quantity: 2, note: '' },
    ])
    expect(JSON.stringify(body)).not.toMatch(/price|unitPrice/i)
  })
})
