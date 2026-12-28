import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { catalog } from '@/data/catalog'
import { restaurants } from '@/data/mock'
import type { CartLine } from '@/types'
import { quoteCart } from '@/services/ordersApi'
import { seedBrowserState } from '@/services/browserState'
import { useCartStore } from './cart'

vi.mock('@/services/ordersApi', () => ({ quoteCart: vi.fn() }))

const line = (overrides: Partial<CartLine> = {}): CartLine => ({
  key: 'bella-italia-pizza',
  restaurantId: 'bella-italia',
  kind: 'dish',
  name: 'Pizza Margherita',
  unitPrice: 10.9,
  quantity: 1,
  dishId: '1',
  optionIds: [],
  optionNames: [],
  note: '',
  ...overrides,
})

describe('cart store', () => {
  beforeEach(() => {
    seedBrowserState({})
    vi.mocked(quoteCart).mockReset()
    setActivePinia(createPinia())
    // Der Katalog kommt zur Laufzeit aus der API; im Test füllen wir ihn mit den Mock-Restaurants.
    catalog.restaurants.splice(0, catalog.restaurants.length, ...restaurants)
  })

  it('startet leer', () => {
    const cart = useCartStore()
    expect(cart.isEmpty).toBe(true)
    expect(cart.total).toBe(0)
  })

  it('führt gleiche Zeilen zusammen und berechnet Summen inklusive Liefergebühr', () => {
    const cart = useCartStore()
    cart.add(line())
    cart.add(line())
    expect(cart.itemCount).toBe(2)
    expect(cart.subtotal).toBe(21.8)
    expect(cart.deliveryFee).toBe(2.49)
    expect(cart.total).toBe(24.29)
  })

  it('parkt Artikel eines anderen Restaurants, bis der Nutzer entscheidet', () => {
    const cart = useCartStore()
    cart.add(line())
    const other = line({ key: 'wok-ramen', restaurantId: 'wok-and-roll', name: 'Ramen' })
    expect(cart.add(other)).toBe(false)
    expect(cart.conflict?.name).toBe('Ramen')
    expect(cart.lines).toHaveLength(1)

    cart.resolveConflict(false)
    expect(cart.conflict).toBeNull()
    expect(cart.restaurantId).toBe('bella-italia')

    cart.add(other)
    cart.resolveConflict(true)
    expect(cart.restaurantId).toBe('wok-and-roll')
    expect(cart.lines).toHaveLength(1)
  })

  it('entfernt Zeilen bei Menge 0 und meldet den fehlenden Mindestbestellwert', () => {
    const cart = useCartStore()
    cart.add(line())
    expect(cart.missingForMinOrder).toBe(4.1)
    cart.setQuantity('bella-italia-pizza', 0)
    expect(cart.isEmpty).toBe(true)
  })

  it('verwendet die Serverpreise, sobald eine Preisvorschau vorliegt', async () => {
    const cart = useCartStore()
    cart.add(line())
    vi.mocked(quoteCart).mockResolvedValue({
      lines: [{ kind: 'dish', name: 'Pizza Margherita', unitPrice: 11.5, quantity: 1, lineTotal: 11.5, available: true }],
      subtotal: 11.5,
      deliveryFee: 2.49,
      total: 13.99,
      tip: 0,
      isOpen: true,
      openUntil: '22:00',
      nextOpen: null,
      scheduleError: null,
      minOrder: 15,
      minOrderMissing: 3.5,
      issues: [],
    })
    await cart.refreshQuote()
    expect(cart.pricing).toEqual({ subtotal: 11.5, deliveryFee: 2.49, tip: 0, total: 13.99, missingForMinOrder: 3.5 })
    expect(cart.canCheckout).toBe(false) // Mindestbestellwert nicht erreicht
  })

  it('sperrt die Kasse bei nicht verfügbaren Artikeln', async () => {
    const cart = useCartStore()
    cart.add(line({ quantity: 2 }))
    vi.mocked(quoteCart).mockResolvedValue({
      lines: [{ kind: 'dish', name: 'Pizza Margherita', unitPrice: 10.9, quantity: 2, lineTotal: 21.8, available: false }],
      subtotal: 21.8,
      deliveryFee: 2.49,
      total: 24.29,
      tip: 0,
      isOpen: true,
      openUntil: '22:00',
      nextOpen: null,
      scheduleError: null,
      minOrder: 15,
      minOrderMissing: 0,
      issues: ['Nicht mehr verfügbar'],
    })
    await cart.refreshQuote()
    expect([...cart.unavailableKeys]).toEqual(['bella-italia-pizza'])
    expect(cart.canCheckout).toBe(false)
  })

  it('zeigt einen Fehler und fällt auf die lokale Schätzung zurück, wenn die Vorschau scheitert', async () => {
    const cart = useCartStore()
    cart.add(line({ quantity: 2 }))
    vi.mocked(quoteCart).mockRejectedValue(new Error('offline'))
    await cart.refreshQuote()
    expect(cart.quote).toBeNull()
    expect(cart.quoteError).not.toBe('')
    expect(cart.pricing.subtotal).toBe(21.8)
    expect(cart.canCheckout).toBe(false)
  })

  it('stellt den Warenkorb aus der Server-Session wieder her und verwirft kaputte Einträge', () => {
    seedBrowserState({ cart: [line(), { key: 'kaputt' }, 'x'] })
    setActivePinia(createPinia())
    expect(useCartStore().lines.map((l) => l.key)).toEqual(['bella-italia-pizza'])
  })

  it('sperrt die Kasse bei geschlossenem Restaurant, bis eine Wunschzeit gewählt ist', async () => {
    const cart = useCartStore()
    cart.add(line({ quantity: 2 }))
    const closed = {
      lines: [{ kind: 'dish' as const, name: 'Pizza Margherita', unitPrice: 10.9, quantity: 2, lineTotal: 21.8, available: true }],
      subtotal: 21.8, deliveryFee: 2.49, tip: 0, total: 24.29, minOrder: 15, minOrderMissing: 0,
      isOpen: false, openUntil: null, nextOpen: 'Morgen ab 11:00', scheduleError: null, issues: [],
    }
    vi.mocked(quoteCart).mockResolvedValue(closed)
    await cart.refreshQuote()
    expect(cart.needsSchedule).toBe(true)
    expect(cart.canCheckout).toBe(false)

    cart.scheduledFor = '2026-11-19T12:00:00.000Z'
    expect(cart.needsSchedule).toBe(false)
    expect(cart.canCheckout).toBe(true)

    vi.mocked(quoteCart).mockResolvedValue({ ...closed, scheduleError: 'Zur gewählten Zeit hat das Restaurant geschlossen.' })
    await cart.refreshQuote()
    expect(cart.canCheckout).toBe(false)
  })

  it('gibt Trinkgeld und Wunschzeit an die Preisvorschau weiter und setzt beides beim Leeren zurück', async () => {
    const cart = useCartStore()
    cart.add(line({ quantity: 2 }))
    vi.mocked(quoteCart).mockResolvedValue({
      lines: [], subtotal: 21.8, deliveryFee: 2.49, tip: 2, total: 26.29, minOrder: 15, minOrderMissing: 0,
      isOpen: true, openUntil: '22:00', nextOpen: null, scheduleError: null, issues: [],
    })
    cart.tip = 2
    cart.scheduledFor = '2026-11-19T12:00:00.000Z'
    await cart.refreshQuote()
    expect(quoteCart).toHaveBeenLastCalledWith(expect.any(Array), { tip: 2, scheduledFor: '2026-11-19T12:00:00.000Z' })
    expect(cart.pricing.total).toBe(26.29)
    cart.clear()
    expect([cart.tip, cart.scheduledFor]).toEqual([0, null])
  })

  it('ergänzt Anmerkungen in älteren gespeicherten Warenkörben', () => {
    const { note: _note, ...old } = line()
    void _note
    seedBrowserState({ cart: [old] })
    setActivePinia(createPinia())
    expect(useCartStore().lines[0]?.note).toBe('')
  })
})
