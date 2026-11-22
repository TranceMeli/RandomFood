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
  const { show } = useToast()

  function addDish(dish: Dish, optionIds: string[] = [], quantity = 1, note = ''): boolean {
    const added = cart.add(dishToCartLine(dish, optionIds, quantity, note))
    if (added) show(t('{name} zum Warenkorb hinzugefügt', { name: tc(dish.name) }))
    return added
  }

  function addGeneratedMenu(): boolean {
    const added = generator.addToCart()
    if (added) show(t('Menü zum Warenkorb hinzugefügt'))
    return added
  }

  return { addDish, addGeneratedMenu }
}
