import { t } from '@/i18n'
import { useRouter } from 'vue-router'
import { getDish } from '@/data/catalog'
import { useCartStore } from '@/stores/cart'
import type { CartLine, Order } from '@/types'
import { dishToCartLine } from '@/utils/cart'
import { useConfirm } from './useConfirm'
import { useToast } from './useToast'

/** „Nochmal bestellen“: legt die Positionen einer früheren Bestellung wieder in den Warenkorb (Preise prüft der Server neu). */
export function useReorder() {
  const cart = useCartStore()
  const router = useRouter()
  const { show } = useToast()
  const { confirm } = useConfirm()

  async function reorder(order: Order): Promise<boolean> {
    const lines: CartLine[] = []
    let skipped = 0
    for (const item of order.items) {
      if (item.kind === 'menu') {
        const ids = item.components.map((c) => c.dishId)
        if (ids.some((id) => !id || !getDish(id))) {
          skipped++
          continue
        }
        const dishIds = ids as string[]
        lines.push({
          key: `menu:${dishIds.join('+')}`,
          restaurantId: order.restaurantId,
          kind: 'menu',
          name: item.name,
          unitPrice: item.unitPrice,
          quantity: item.quantity,
          optionIds: [],
          optionNames: [],
          note: item.note,
          menuDishIds: dishIds,
          components: item.components,
        })
      } else {
        const dish = item.dishId ? getDish(item.dishId) : undefined
        if (!dish) {
          skipped++
          continue
        }
        lines.push(dishToCartLine(dish, item.options.map((o) => o.id), item.quantity, item.note))
      }
    }

    if (!lines.length) {
      show(t('Die Gerichte dieser Bestellung gibt es nicht mehr.'))
      return false
    }
    if (cart.restaurantId && cart.restaurantId !== order.restaurantId) {
      const replace = await confirm({
        title: t('Neuen Warenkorb beginnen?'),
        message: t('Dein Warenkorb enthält Artikel eines anderen Restaurants. Er wird geleert und durch die Bestellung von {name} ersetzt.', { name: order.restaurantName }),
        confirmLabel: t('Warenkorb ersetzen'),
        danger: true,
      })
      if (!replace) return false
      cart.clear()
    }
    for (const line of lines) cart.add(line)
    show(skipped ? t('Bestellung übernommen, {n} Artikel gibt es nicht mehr.', { n: skipped }) : t('Bestellung in den Warenkorb gelegt'))
    await router.push('/cart')
    return true
  }

  return { reorder }
}
