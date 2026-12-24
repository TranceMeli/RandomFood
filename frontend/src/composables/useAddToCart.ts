import { t, tc } from '@/i18n'
import { useCartStore } from '@/stores/cart'
import { useMenuGeneratorStore } from '@/stores/menuGenerator'
import type { Dish } from '@/types'
import { dishToCartLine } from '@/utils/cart'
import { useToast } from './useToast'

/** Bündelt „in den Warenkorb“ inklusive Rückmeldung; Restaurantkonflikte zeigt der CartConflictDialog. */
export function useAddToCart() {
  const cart = useCartStore()
  const generator = useMenuGeneratorStore()
  const { show, showGrouped } = useToast()

  function addDish(dish: Dish, optionIds: string[] = [], quantity = 1, note = ''): boolean {
    const line = dishToCartLine(dish, optionIds, quantity, note)
    const before = cart.lines.find((l) => l.key === line.key)?.quantity ?? 0
    const added = cart.add(line)
    if (added) {
      // Mehrere Gerichte kurz hintereinander ergeben einen Hinweis („3 Artikel hinzugefügt“) mit Rückgängig für das letzte.
      showGrouped(
        'cart-add',
        (count) => (count === 1 ? t('{name} zum Warenkorb hinzugefügt', { name: tc(dish.name) }) : t('{n} Artikel zum Warenkorb hinzugefügt', { n: count })),
        4000,
        { label: t('Rückgängig'), run: () => (before === 0 ? cart.remove(line.key) : cart.setQuantity(line.key, before)) },
      )
    }
    return added
  }

  function addGeneratedMenu(): boolean {
    const added = generator.addToCart()
    if (added) show(t('Menü zum Warenkorb hinzugefügt'))
    return added
  }

  return { addDish, addGeneratedMenu }
}
