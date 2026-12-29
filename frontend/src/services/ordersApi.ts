import type { CartLine, CartLineComponent, DeliveryDetails, IssueReason, IssueStatus, Order, OrderStatus, PaymentMethod, PaymentStatus } from '@/types'
import { cartLinesToApi } from '@/utils/cart'
import { api } from './api'

export interface QuoteLine {
  kind: 'dish' | 'menu'
  name: string
  unitPrice: number
  quantity: number
  lineTotal: number
  available: boolean
}

export interface Quote {
  lines: QuoteLine[]
  subtotal: number
  deliveryFee: number
  tip: number
  total: number
  minOrder: number
  minOrderMissing: number
  /** `false`: Das Restaurant hat gerade geschlossen (Bestellung nur mit Wunschzeit). `null`: unbekannt. */
  isOpen: boolean | null
  openUntil: string | null
  nextOpen: string | null
  /** Grund, warum die Wunschzeit nicht passt. */
  scheduleError: string | null
  issues: string[]
}

interface ApiQuote {
  lines: { kind: 'dish' | 'menu'; name: string; unit_price: string; quantity: number; line_total: string; available: boolean }[]
  subtotal: string
  delivery_fee: string
  tip: string
  total: string
  min_order: string
  min_order_missing: string
  is_open: boolean | null
  open_until: string | null
  next_open: string | null
  schedule_error: string | null
  issues: string[]
}

/** Lässt den Server den Warenkorb berechnen (verbindliche Preise, Verfügbarkeit, Mindestbestellwert). */
export async function quoteCart(lines: CartLine[], options: { tip?: number; scheduledFor?: string | null } = {}): Promise<Quote> {
  const { data } = await api.post<ApiQuote>('/cart/quote/', {
    lines: cartLinesToApi(lines),
    tip: (options.tip ?? 0).toFixed(2),
    scheduled_for: options.scheduledFor ?? null,
  })
  return {
    lines: data.lines.map((l) => ({
      kind: l.kind,
      name: l.name,
      unitPrice: Number(l.unit_price),
      quantity: l.quantity,
      lineTotal: Number(l.line_total),
      available: l.available,
    })),
    subtotal: Number(data.subtotal),
    deliveryFee: Number(data.delivery_fee),
    tip: Number(data.tip),
    total: Number(data.total),
    minOrder: Number(data.min_order),
    minOrderMissing: Number(data.min_order_missing),
    isOpen: data.is_open,
    openUntil: data.open_until,
    nextOpen: data.next_open,
    scheduleError: data.schedule_error,
    issues: data.issues,
  }
}

interface ApiOrder {
  id: string
  status: OrderStatus
  status_label: string
  created_at: string
  scheduled_for: string | null
  estimated_arrival: string
  restaurant: string
  restaurant_name: string
  restaurant_phone: string
  items: {
    id: number
    dish: number | null
    kind: 'dish' | 'menu'
    name: string
    unit_price: string
    quantity: number
    line_total: string
    note: string
    options: { id: string; group: string; name: string; price: string }[]
    components: { course: CartLineComponent['course']; dish?: number; name: string; choice?: string; price: string }[]
  }[]
  subtotal: string
  delivery_fee: string
  tip: string
  total: string
  guest: boolean
  access_token: string | null
  delivery: { name: string; email: string; phone: string; street: string; zip_code: string; city: string; note: string }
  payment: { method: PaymentMethod; status: PaymentStatus; amount: string }
  history: { status: OrderStatus; created_at: string }[]
  allowed_next: OrderStatus[]
  issue: {
    reason: IssueReason
    items: number[]
    message: string
    status: IssueStatus
    refund_amount: string
    suggested_refund: string
    resolution_note: string
    created_at: string
    resolved_at: string | null
  } | null
  can_report_issue: boolean
  can_resolve_issue: boolean
}

export const toOrder = (o: ApiOrder): Order => ({
  id: o.id,
  status: o.status,
  statusLabel: o.status_label,
  createdAt: o.created_at,
  scheduledFor: o.scheduled_for,
  estimatedArrival: o.estimated_arrival,
  restaurantId: o.restaurant,
  restaurantName: o.restaurant_name,
  restaurantPhone: o.restaurant_phone,
  items: o.items.map((i) => ({
    id: i.id,
    dishId: i.dish === null ? null : String(i.dish),
    kind: i.kind,
    name: i.name,
    unitPrice: Number(i.unit_price),
    quantity: i.quantity,
    lineTotal: Number(i.line_total),
    note: i.note,
    options: i.options.map((x) => ({ id: x.id, group: x.group, name: x.name, price: Number(x.price) })),
    components: i.components.map((c) => ({
      course: c.course,
      dishId: c.dish === undefined ? undefined : String(c.dish),
      name: c.name,
      choice: c.choice,
      price: Number(c.price),
    })),
  })),
  subtotal: Number(o.subtotal),
  deliveryFee: Number(o.delivery_fee),
  tip: Number(o.tip),
  total: Number(o.total),
  guest: o.guest,
  accessToken: o.access_token,
  delivery: {
    name: o.delivery.name,
    email: o.delivery.email,
    phone: o.delivery.phone,
    street: o.delivery.street,
    zipCode: o.delivery.zip_code,
    city: o.delivery.city,
    note: o.delivery.note,
  },
  payment: { method: o.payment.method, status: o.payment.status, amount: Number(o.payment.amount) },
  history: o.history.map((h) => ({ status: h.status, createdAt: h.created_at })),
  allowedNext: o.allowed_next,
  issue: o.issue && {
    reason: o.issue.reason,
    items: o.issue.items,
    message: o.issue.message,
    status: o.issue.status,
    refundAmount: Number(o.issue.refund_amount),
    suggestedRefund: Number(o.issue.suggested_refund),
    resolutionNote: o.issue.resolution_note,
    createdAt: o.issue.created_at,
    resolvedAt: o.issue.resolved_at,
  },
  canReportIssue: o.can_report_issue,
  canResolveIssue: o.can_resolve_issue,
})

export async function createOrder(lines: CartLine[], details: DeliveryDetails, idempotencyKey: string): Promise<Order> {
  const { data } = await api.post<ApiOrder>('/orders/', {
    lines: cartLinesToApi(lines),
    delivery: {
      name: details.name,
      email: details.email,
      phone: details.phone,
      street: details.street,
      zip_code: details.zip,
      city: details.city,
      note: details.note,
    },
    payment_method: details.payment,
    tip: details.tip.toFixed(2),
    scheduled_for: details.scheduledFor,
    idempotency_key: idempotencyKey,
  })
  return toOrder(data)
}

/** `token` ist der geheime Schlüssel einer Gast-Bestellung (für angemeldete Besitzer nicht nötig). */
export async function fetchOrder(reference: string, token?: string | null): Promise<Order> {
  const { data } = await api.get<ApiOrder>(`/orders/${encodeURIComponent(reference)}/`, { params: token ? { token } : {} })
  return toOrder(data)
}

export async function setOrderStatus(reference: string, status: OrderStatus, token?: string | null): Promise<Order> {
  const { data } = await api.post<ApiOrder>(`/orders/${encodeURIComponent(reference)}/status/`, { status }, { params: token ? { token } : {} })
  return toOrder(data)
}

/** Meldet ein Problem mit einer gelieferten Bestellung (Besitzer oder Gast mit Schlüssel). */
export async function reportIssue(
  reference: string,
  report: { reason: IssueReason; items: number[]; message: string },
  token?: string | null,
): Promise<Order> {
  const { data } = await api.post<ApiOrder>(`/orders/${encodeURIComponent(reference)}/issue/`, report, { params: token ? { token } : {} })
  return toOrder(data)
}

/** Restaurant oder Administrator entscheidet über die Meldung. Ohne Betrag gilt der Vorschlag des Servers. */
export async function resolveIssue(
  reference: string,
  decision: { decision: 'approve' | 'reject'; refundAmount?: number | null; note: string },
): Promise<Order> {
  const { data } = await api.post<ApiOrder>(`/orders/${encodeURIComponent(reference)}/issue/resolve/`, {
    decision: decision.decision,
    refund_amount: decision.refundAmount == null ? null : decision.refundAmount.toFixed(2),
    note: decision.note,
  })
  return toOrder(data)
}

/** Ordnet eine Gast-Bestellung dem angemeldeten Konto zu. */
export async function claimOrder(reference: string, token: string): Promise<Order> {
  const { data } = await api.post<ApiOrder>(`/orders/${encodeURIComponent(reference)}/claim/`, null, { params: { token } })
  return toOrder(data)
}

export type OrderScope = 'mine' | 'restaurant' | 'all'

/** Bestellliste. `mine` = eigene, `restaurant` = meiner Restaurants, `all` = alles, was ich sehen darf (Admin: alle). */
export async function listOrders(params: { scope?: OrderScope; status?: OrderStatus | ''; restaurant?: string } = {}): Promise<Order[]> {
  const query: Record<string, string> = {}
  if (params.scope && params.scope !== 'all') query.scope = params.scope
  if (params.status) query.status = params.status
  if (params.restaurant) query.restaurant = params.restaurant
  return (await api.get<ApiOrder[]>('/orders/', { params: query })).data.map(toOrder)
}
