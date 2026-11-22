/**
 * Typen und kleine Hilfen für den Menügenerator.
 *
 * Die Auswahllogik liegt im Backend (backend/menu_generator/services/generator.py), weil nur dort
 * Verfügbarkeit, Budget und Allergene verbindlich geprüft werden; das Frontend zeigt das Ergebnis.
 */
import type { AllergenId, CourseType, DietFilter, Dish } from '@/types'
import { round2 } from './format'

export type CourseCount = 2 | 3 | 4

export interface GeneratorSettings {
  /** `null` = freie Überraschung über alle Küchen. */
  cuisineId: string | null
  diet: DietFilter
  courseCount: CourseCount
  /** Höchstbetrag pro Person in Euro (ohne Lieferkosten). */
  maxBudget: number
  excludedAllergens: AllergenId[]
  excludedDishIds: string[]
}

export interface MenuSlot {
  course: CourseType
  dish: Dish
  locked: boolean
}

export interface GeneratedMenu {
  restaurantId: string
  slots: MenuSlot[]
}

export interface GenerationFailure {
  reason: string
  message: string
  suggestions: string[]
}

export const DEFAULT_SETTINGS: GeneratorSettings = {
  cuisineId: null,
  diet: 'all',
  courseCount: 3,
  maxBudget: 35,
  excludedAllergens: [],
  excludedDishIds: [],
}

/** Anzeigepreis; verbindlich ist der Preis, den das Backend liefert. */
export const menuTotal = (menu: GeneratedMenu): number => round2(menu.slots.reduce((sum, s) => sum + s.dish.price, 0))
