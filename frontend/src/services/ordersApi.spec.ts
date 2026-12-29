import { describe, expect, it } from 'vitest'
import { toOrder } from './ordersApi'

const api = {
  id: 'RF-ABC',
  status: 'pending',
  status_label: 'Ausstehend',
  created_at: '2026-11-18T11:00:00Z',
  scheduled_for: null,
  estimated_arrival: '2026-11-18T11:40:00Z',
  restaurant: 'bella-italia',
  restaurant_name: 'Bella Italia',
  restaurant_phone: '030 5550 1001',
  items: [
    {
      id: 1,
      dish: 6,
      kind: 'dish',
      name: 'Pizza Margherita',
      unit_price: '12.40',
      quantity: 2,
      line_total: '24.80',
      note: 'ohne Basilikum',
      options: [{ id: 'extra-cheese', group: 'Extras', name: 'Extra Käse', price: '1.50' }],
      components: [],
    },
    { id: 2, dish: null, kind: 'menu', name: '3-Gänge-Menü', unit_price: '26.90', quantity: 1, line_total: '26.90', note: '', options: [], components: [{ course: 'main', dish: 9, name: 'Lasagne', price: '12.90' }] },
  ],
  subtotal: '51.70',
  delivery_fee: '2.49',
  tip: '2.00',
  total: '56.19',
  guest: true,
  access_token: 'geheim',
  issue: null,
  can_report_issue: false,
  can_resolve_issue: false,
  delivery: { name: 'Anna', email: 'a@example.com', phone: '030 1', street: 'Teststraße 1', zip_code: '10115', city: 'Berlin', note: '' },
  payment: { method: 'card', status: 'paid', amount: '56.19' },
  history: [{ status: 'pending', created_at: '2026-11-18T11:00:00Z' }],
  allowed_next: ['cancelled'],
} as unknown as Parameters<typeof toOrder>[0]

describe('Bestellung aus der API', () => {
  const order = toOrder(api)

  it('wandelt Geldbeträge von Strings in Zahlen', () => {
    expect(order.total).toBe(56.19)
    expect(order.items[0]).toMatchObject({ unitPrice: 12.4, lineTotal: 24.8 })
    expect(order.items[0]?.options[0]?.price).toBe(1.5)
    expect(order.payment.amount).toBe(56.19)
  })

  it('übernimmt IDs als Strings und lässt gelöschte Gerichte (null) zu', () => {
    expect(order.items[0]?.dishId).toBe('6')
    expect(order.items[1]?.dishId).toBeNull()
    expect(order.items[1]?.components[0]?.dishId).toBe('9')
  })

  it('übernimmt eine gemeldete Beanstandung mit Beträgen als Zahlen', () => {
    const withIssue = toOrder({
      ...api,
      can_resolve_issue: true,
      issue: {
        reason: 'missing_item',
        items: [1],
        message: 'fehlt',
        status: 'open',
        refund_amount: '0.00',
        suggested_refund: '24.80',
        resolution_note: '',
        created_at: '2026-11-18T12:00:00Z',
        resolved_at: null,
      },
    } as never)
    expect(withIssue.issue).toMatchObject({ reason: 'missing_item', items: [1], status: 'open', suggestedRefund: 24.8, refundAmount: 0 })
    expect(withIssue.canResolveIssue).toBe(true)
  })

  it('benennt Felder von snake_case nach camelCase um', () => {
    expect(order).toMatchObject({ restaurantName: 'Bella Italia', accessToken: 'geheim', guest: true, allowedNext: ['cancelled'], issue: null, canReportIssue: false, canResolveIssue: false })
    expect(order.delivery.zipCode).toBe('10115')
    expect(order.history[0]).toEqual({ status: 'pending', createdAt: '2026-11-18T11:00:00Z' })
  })
})
