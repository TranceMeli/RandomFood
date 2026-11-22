import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { getRestaurant } from '@/data/catalog'
import { apiErrorMessage } from '@/utils/errors'
import { quoteCart, type Quote } from '@/services/ordersApi'
import type { CartLine } from '@/types'
import { round2 } from '@/utils/format'

const STORAGE_KEY = 'randomfood:cart'

const isLine = (l: unknown): l is CartLine => {
  const x = l as CartLine
  return (
    !!x &&
    typeof x.key === 'string' &&
    typeof x.restaurantId === 'string' &&
    (x.kind === 'dish' ? typeof x.dishId === 'string' : x.kind === 'menu' && Array.isArray(x.menuDishIds)) &&
    typeof x.quantity === 'number' &&
    Array.isArray(x.optionIds)
  )
}

const load = (): CartLine[] => {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    // Ältere Warenkörbe ohne Anmerkung werden ergänzt statt verworfen.
    return Array.isArray(parsed) ? parsed.filter(isLine).map((l) => ({ ...l, note: typeof l.note === 'string' ? l.note : '' })) : []
  } catch {
    return []
  }
}

/**
 * Warenkorb: nimmt einzelne Gerichte und ganze Menüs auf, aber nur von einem Restaurant.
 * Beim Hinzufügen aus einem anderen Restaurant wird die Zeile in `conflict` geparkt,
 * bis der Nutzer entscheidet (Warenkorb leeren oder abbrechen).
 *
 * Die lokalen Summen sind nur eine schnelle Anzeige. Verbindlich ist die Preisvorschau des
 * Servers (`quote`/`pricing`); bestellt wird ausschließlich mit IDs und Mengen.
 */
export const useCartStore = defineStore('cart', () => {
  const lines = ref<CartLine[]>(load())
  const conflict = ref<CartLine | null>(null)
  const quote = ref<Quote | null>(null)
  const quoteError = ref('')
  /** Wahl im Checkout: Trinkgeld und Wunschzeit (ISO) – beides fließt in die Preisvorschau ein. */
  const tip = ref(0)
  const scheduledFor = ref<string | null>(null)

  const restaurantId = computed(() => lines.value[0]?.restaurantId ?? null)
  const restaurant = computed(() => (restaurantId.value ? getRestaurant(restaurantId.value) : undefined))
  const itemCount = computed(() => lines.value.reduce((sum, l) => sum + l.quantity, 0))
  const isEmpty = computed(() => lines.value.length === 0)

  // Lokale Schätzung (sofort verfügbar).
  const subtotal = computed(() => round2(lines.value.reduce((sum, l) => sum + l.unitPrice * l.quantity, 0)))
  const deliveryFee = computed(() => (isEmpty.value ? 0 : (restaurant.value?.deliveryFee ?? 0)))
  const total = computed(() => round2(subtotal.value + deliveryFee.value))
  const missingForMinOrder = computed(() =>
    isEmpty.value ? 0 : round2(Math.max(0, (restaurant.value?.minOrder ?? 0) - subtotal.value)),
  )

  /** Beträge für die Anzeige: Serverwerte, solange vorhanden, sonst die lokale Schätzung. */
  const pricing = computed(() =>
    quote.value
      ? {
          subtotal: quote.value.subtotal,
          deliveryFee: quote.value.deliveryFee,
          tip: quote.value.tip,
          total: quote.value.total,
          missingForMinOrder: quote.value.minOrderMissing,
        }
      : {
          subtotal: subtotal.value,
          deliveryFee: deliveryFee.value,
          tip: tip.value,
          total: round2(total.value + tip.value),
          missingForMinOrder: missingForMinOrder.value,
        },
  )

  /** Das Restaurant hat gerade geschlossen und es ist keine Wunschzeit gewählt. */
  const needsSchedule = computed(() => quote.value?.isOpen === false && !scheduledFor.value)

  /** Nicht mehr verfügbare Positionen laut Server (gleiche Reihenfolge wie `lines`). */
  const unavailableKeys = computed(
    () => new Set(quote.value ? lines.value.filter((_, i) => quote.value?.lines[i]?.available === false).map((l) => l.key) : []),
  )
  const canCheckout = computed(
    () =>
      !isEmpty.value &&
      !quoteError.value &&
      pricing.value.missingForMinOrder === 0 &&
      unavailableKeys.value.size === 0 &&
      !needsSchedule.value &&
      !quote.value?.scheduleError,
  )

  /** Gibt `false` zurück, wenn die Zeile wegen eines Restaurantwechsels geparkt wurde. */
  function add(line: CartLine): boolean {
    if (restaurantId.value && restaurantId.value !== line.restaurantId) {
      conflict.value = line
      return false
    }
    const existing = lines.value.find((l) => l.key === line.key)
    if (existing) existing.quantity = Math.min(existing.quantity + line.quantity, 20)
    else lines.value.push({ ...line })
    return true
  }

  function resolveConflict(replaceCart: boolean): void {
    const pending = conflict.value
    conflict.value = null
    if (!pending || !replaceCart) return
    lines.value = [{ ...pending }]
  }

  function setQuantity(key: string, quantity: number): void {
    if (quantity <= 0) return remove(key)
    const line = lines.value.find((l) => l.key === key)
    if (line) line.quantity = Math.min(quantity, 20)
  }

  function remove(key: string): void {
    lines.value = lines.value.filter((l) => l.key !== key)
  }

  function clear(): void {
    lines.value = []
    tip.value = 0
    scheduledFor.value = null
  }

  // Nur die jeweils neueste Antwort zählt.
  let sequence = 0

  async function refreshQuote(): Promise<void> {
    const mine = ++sequence
    if (isEmpty.value) {
      quote.value = null
      quoteError.value = ''
      return
    }
    try {
      const result = await quoteCart(lines.value, { tip: tip.value, scheduledFor: scheduledFor.value })
      if (mine !== sequence) return
      quote.value = result
      quoteError.value = ''
    } catch (error) {
      if (mine !== sequence) return
      quote.value = null
      quoteError.value = apiErrorMessage(error, { fallback: 'Der Warenkorb konnte nicht geprüft werden.' })
    }
  }

  let timer: ReturnType<typeof setTimeout> | undefined
  watch(
    lines,
    (value) => {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(value))
      } catch {
        // Speicher nicht verfügbar: Der Warenkorb gilt dann nur für diese Sitzung.
      }
      clearTimeout(timer)
      timer = setTimeout(refreshQuote, 250)
    },
    { deep: true },
  )

  // Trinkgeld oder Wunschzeit geändert: Preisvorschau sofort neu holen.
  watch([tip, scheduledFor], () => {
    clearTimeout(timer)
    timer = setTimeout(refreshQuote, 100)
  })

  return {
    lines,
    conflict,
    quote,
    quoteError,
    tip,
    scheduledFor,
    needsSchedule,
    restaurantId,
    restaurant,
    itemCount,
    isEmpty,
    subtotal,
    deliveryFee,
    total,
    missingForMinOrder,
    pricing,
    unavailableKeys,
    canCheckout,
    add,
    resolveConflict,
    setQuantity,
    remove,
    clear,
    refreshQuote,
  }
})
