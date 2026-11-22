import type { CartLine, Dish, DishOption, OptionGroup } from '@/types'
import { t } from '@/i18n'
import { round2 } from './format'

/** Auswahl im Gerichtdetail: Gruppen-ID → gewählte Options-IDs. */
export type Selection = Record<string, string[]>

/** Vorauswahl: bei Pflichtgruppen die Standardoption, sonst nichts. */
export function defaultSelection(dish: Dish): Selection {
  const selection: Selection = {}
  for (const g of dish.optionGroups) {
    selection[g.id] = g.required ? g.options.filter((o) => o.isDefault).slice(0, g.minSelect).map((o) => o.id) : []
  }
  return selection
}

export const selectedOptionIds = (selection: Selection): string[] => Object.values(selection).flat()

/** Fehlermeldung je Gruppe (Gruppen-ID → Text), leer wenn die Auswahl gültig ist. */
export function validateSelection(dish: Dish, selection: Selection): Record<string, string> {
  const errors: Record<string, string> = {}
  for (const g of dish.optionGroups) {
    const count = selection[g.id]?.length ?? 0
    if (count < g.minSelect) {
      errors[g.id] =
        g.maxSelect === 1
          ? t('Bitte wähle eine Option für „{name}“.', { name: g.name })
          : t('Bitte wähle mindestens {n} Optionen für „{name}“.', { n: g.minSelect, name: g.name })
    } else if (count > g.maxSelect) {
      errors[g.id] = t('Höchstens {n} Optionen möglich.', { n: g.maxSelect })
    }
  }
  return errors
}

const allOptions = (dish: Dish): DishOption[] => dish.optionGroups.flatMap((g: OptionGroup) => g.options)

/** Baut aus einem Gericht und den gewählten Optionen eine Warenkorbzeile. Der Preis ist nur die Anzeige; den echten berechnet der Server. */
export function dishToCartLine(dish: Dish, optionIds: string[] = [], quantity = 1, note = ''): CartLine {
  const chosen = allOptions(dish).filter((o) => optionIds.includes(o.id))
  const cleanNote = note.trim()
  return {
    key: `${dish.id}|${chosen.map((o) => o.id).sort().join(',')}|${cleanNote.toLowerCase()}`,
    restaurantId: dish.restaurantId,
    kind: 'dish',
    name: dish.name,
    unitPrice: round2(dish.price + chosen.reduce((sum, o) => sum + o.price, 0)),
    quantity,
    dishId: dish.id,
    optionIds: chosen.map((o) => o.id),
    optionNames: chosen.map((o) => o.name),
    note: cleanNote,
  }
}

/** Positionen im Format des Servers: nur IDs, Optionen, Anmerkung und Mengen – nie Preise. */
export const cartLinesToApi = (lines: CartLine[]) =>
  lines.map((l) =>
    l.kind === 'menu'
      ? { type: 'menu' as const, dishes: (l.menuDishIds ?? []).map(Number), quantity: l.quantity, note: l.note }
      : { type: 'dish' as const, dish: Number(l.dishId), options: l.optionIds, quantity: l.quantity, note: l.note },
  )
