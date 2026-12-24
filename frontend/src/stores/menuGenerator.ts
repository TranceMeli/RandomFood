import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { getRestaurant } from '@/data/catalog'
import { t } from '@/i18n'
import * as generatorApi from '@/services/menuGeneratorApi'
import type { CourseType } from '@/types'
import {
  DEFAULT_SETTINGS,
  menuTotal,
  type GeneratedMenu,
  type GenerationFailure,
  type GeneratorSettings,
} from '@/utils/menuGenerator'
import { useCartStore } from './cart'

// Mindestdauer in ms: Der Server antwortet sofort, aber ein Würfel-Moment lässt das Ergebnis weniger beliebig wirken.
const MIN_GENERATE_MS = 1400
const MIN_REROLL_MS = 1000

/** Künstliche Wartezeit; entfällt bei „Bewegung reduzieren“ und in den Unit-Tests. */
function pause(ms: number): Promise<void> {
  const reduce = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  if (reduce || import.meta.env.MODE === 'test') return Promise.resolve()
  return new Promise((resolve) => setTimeout(resolve, ms))
}

/**
 * Zustand des Generators. Die Auswahl und alle Prüfungen (Budget, Ernährung, Allergene,
 * Verfügbarkeit) macht das Backend; der Store hält Eingaben und das letzte Ergebnis.
 */
export const useMenuGeneratorStore = defineStore('menuGenerator', () => {
  const settings = ref<GeneratorSettings>({ ...DEFAULT_SETTINGS })
  const menu = ref<GeneratedMenu | null>(null)
  const failure = ref<GenerationFailure | null>(null)
  const issues = ref<string[]>([])
  const servings = ref(1)
  const busy = ref(false)
  /** Menü vor der letzten Änderung (Neu generieren, Tauschen, Ausschließen), für „Rückgängig“. */
  const previous = ref<{ menu: GeneratedMenu; issues: string[] } | null>(null)

  const snapshot = (): void => {
    if (menu.value) previous.value = JSON.parse(JSON.stringify({ menu: menu.value, issues: issues.value }))
  }

  const restaurant = computed(() => (menu.value ? getRestaurant(menu.value.restaurantId) : undefined))
  const total = computed(() => (menu.value ? menuTotal(menu.value) : 0))

  // Nur die jeweils neueste Antwort darf den Zustand setzen (verhindert veraltete Ergebnisse).
  let sequence = 0

  async function run(call: () => Promise<generatorApi.MenuResponse>, minMs = 450): Promise<void> {
    if (busy.value) return
    const mine = ++sequence
    busy.value = true
    try {
      // Die Antwort kommt in Millisekunden; ohne kurze Pause wirkt das Würfeln wie ein Seitenwechsel.
      const [result] = await Promise.all([call(), pause(minMs)])
      if (mine !== sequence) return
      snapshot()
      menu.value = result.menu
      issues.value = result.issues
      failure.value = null
    } catch (error) {
      if (mine === sequence) failure.value = generatorApi.toFailure(error)
    } finally {
      busy.value = false
    }
  }

  /** Neues Menü ohne Rücksicht auf bisherige Sperren (Formular absenden). */
  async function generate(): Promise<void> {
    snapshot()
    menu.value = null
    issues.value = []
    await run(() => generatorApi.generate(settings.value, null), MIN_GENERATE_MS)
  }

  /** Neu würfeln, gesperrte Gänge bleiben erhalten. */
  const regenerate = (): Promise<void> => run(() => generatorApi.generate(settings.value, menu.value), MIN_REROLL_MS)

  async function swap(course: CourseType): Promise<void> {
    const current = menu.value
    if (current) await run(() => generatorApi.swap(settings.value, current, course))
  }

  /** Stellt das Menü vor der letzten Änderung wieder her. */
  function undo(): void {
    if (!previous.value) return
    sequence++ // eine noch laufende Antwort darf das Menü nicht wieder überschreiben
    menu.value = previous.value.menu
    issues.value = previous.value.issues
    failure.value = null
    previous.value = null
  }

  function toggleLock(course: CourseType): void {
    const slot = menu.value?.slots.find((s) => s.course === course)
    if (slot) slot.locked = !slot.locked
  }

  /** Schließt ein Gericht dauerhaft aus und tauscht den betroffenen Gang. */
  async function excludeDish(dishId: string, course: CourseType): Promise<void> {
    if (!settings.value.excludedDishIds.includes(dishId)) settings.value.excludedDishIds.push(dishId)
    await swap(course)
  }

  function includeDish(dishId: string): void {
    settings.value.excludedDishIds = settings.value.excludedDishIds.filter((id) => id !== dishId)
  }

  function reset(): void {
    settings.value = { ...DEFAULT_SETTINGS, excludedAllergens: [], excludedDishIds: [] }
    menu.value = null
    previous.value = null
    failure.value = null
    issues.value = []
    servings.value = 1
  }

  // Nach geänderten Einstellungen das bestehende Menü vom Backend neu prüfen lassen.
  let timer: ReturnType<typeof setTimeout> | undefined
  watch(
    () => JSON.stringify(settings.value),
    () => {
      clearTimeout(timer)
      timer = setTimeout(async () => {
        const current = menu.value
        if (!current || busy.value) return
        const mine = ++sequence
        try {
          const found = await generatorApi.validate(settings.value, current)
          if (mine === sequence) issues.value = found
        } catch {
          // Prüfung ist nur ein Hinweis; Fehler werden beim nächsten Generieren sichtbar.
        }
      }, 300)
    },
  )

  /** Übernimmt das Menü als eine Warenkorbposition. Gibt `false` bei Restaurantkonflikt zurück. */
  function addToCart(): boolean {
    if (!menu.value || !restaurant.value) return false
    const cart = useCartStore()
    return cart.add({
      key: `menu:${menu.value.slots.map((s) => s.dish.id).join('+')}`,
      restaurantId: restaurant.value.id,
      kind: 'menu',
      name: t('{n}-Gänge-Menü', { n: menu.value.slots.length }),
      unitPrice: total.value,
      quantity: servings.value,
      optionIds: [],
      optionNames: [],
      note: '',
      menuDishIds: menu.value.slots.map((s) => s.dish.id),
      components: menu.value.slots.map((s) => ({ course: s.course, dishId: s.dish.id, name: s.dish.name, price: s.dish.price })),
    })
  }

  async function save(name: string): Promise<void> {
    if (menu.value) await generatorApi.saveMenu(menu.value, name, settings.value)
  }

  return {
    settings,
    menu,
    failure,
    issues,
    servings,
    busy,
    previous,
    restaurant,
    total,
    generate,
    regenerate,
    swap,
    undo,
    toggleLock,
    excludeDish,
    includeDish,
    reset,
    addToCart,
    save,
  }
})
