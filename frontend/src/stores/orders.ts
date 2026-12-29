import { t } from '@/i18n'
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { guestOrders } from '@/services/guestOrders'
import * as ordersApi from '@/services/ordersApi'
import type { DeliveryDetails, Order, OrderStatus } from '@/types'
import { useCartStore } from './cart'

/** Bestellungen. Preise und Status liegen ausschließlich beim Server; der Client zeigt sie nur an. */
export const useOrdersStore = defineStore('orders', () => {
  const current = ref<Order | null>(null)

  /** Gibt die Bestellung zurück und leert den Warenkorb erst nach Erfolg. Gast-Schlüssel werden gemerkt. */
  async function placeOrder(details: DeliveryDetails, idempotencyKey: string): Promise<Order> {
    const cart = useCartStore()
    if (cart.isEmpty) throw new Error(t('Der Warenkorb ist leer.'))
    const order = await ordersApi.createOrder(cart.lines, details, idempotencyKey)
    if (order.guest && order.accessToken) guestOrders.remember(order.id, order.accessToken)
    current.value = order
    cart.clear()
    return order
  }

  /** `token` (Gast-Schlüssel) wird, wenn nicht übergeben, aus dem Browser-Speicher gelesen. */
  const tokenFor = (reference: string, token?: string | null): string | null => token ?? guestOrders.tokenFor(reference)

  async function load(reference: string, token?: string | null): Promise<Order> {
    const order = await ordersApi.fetchOrder(reference, tokenFor(reference, token))
    current.value = order
    return order
  }

  async function changeStatus(reference: string, status: OrderStatus, token?: string | null): Promise<Order> {
    const order = await ordersApi.setOrderStatus(reference, status, tokenFor(reference, token))
    current.value = order
    return order
  }

  async function reportIssue(reference: string, report: Parameters<typeof ordersApi.reportIssue>[1], token?: string | null): Promise<Order> {
    const order = await ordersApi.reportIssue(reference, report, tokenFor(reference, token))
    current.value = order
    return order
  }

  async function resolveIssue(reference: string, decision: Parameters<typeof ordersApi.resolveIssue>[1]): Promise<Order> {
    const order = await ordersApi.resolveIssue(reference, decision)
    current.value = order
    return order
  }

  /** Gast-Bestellung dem angemeldeten Konto zuordnen; der Gast-Schlüssel wird danach nicht mehr gebraucht. */
  async function claim(reference: string, token?: string | null): Promise<Order> {
    const key = tokenFor(reference, token)
    if (!key) throw new Error(t('Kein Zugriffsschlüssel für diese Bestellung.'))
    const order = await ordersApi.claimOrder(reference, key)
    guestOrders.forget(reference)
    current.value = order
    return order
  }

  return { current, placeOrder, load, changeStatus, claim, reportIssue, resolveIssue }
})
