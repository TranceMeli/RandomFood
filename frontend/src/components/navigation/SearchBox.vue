<script setup lang="ts">
import { t, tc } from '@/i18n'
import { Pizza, Search, Store, UtensilsCrossed } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useRouter, type RouteLocationRaw } from 'vue-router'
import { catalog } from '@/data/catalog'

/**
 * Suche mit Vorschlägen für Küchen, Restaurants und Gerichte (Combobox-Muster mit Pfeiltasten).
 * Enter ohne Auswahl sucht in der Restaurantübersicht.
 */
const props = withDefaults(defineProps<{ id: string; large?: boolean; placeholder?: string }>(), {
  large: false,
  placeholder: t('Restaurant, Küche oder Gericht'),
})

interface Suggestion {
  key: string
  kind: 'cuisine' | 'restaurant' | 'dish'
  label: string
  hint: string
  to: RouteLocationRaw
}

const router = useRouter()
const term = ref('')
const open = ref(false)
const active = ref(-1)

const norm = (text: string) => text.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')

const suggestions = computed<Suggestion[]>(() => {
  const q = norm(term.value.trim())
  if (q.length < 2) return []
  const cuisines = catalog.cuisines
    .filter((c) => norm(c.name).includes(q))
    .slice(0, 2)
    .map<Suggestion>((c) => ({ key: `c-${c.id}`, kind: 'cuisine', label: t(c.name), hint: t('Küche'), to: { path: '/restaurants', query: { cuisine: c.id } } }))
  const restaurants = catalog.restaurants
    .filter((r) => norm(r.name).includes(q))
    .slice(0, 3)
    .map<Suggestion>((r) => ({ key: `r-${r.id}`, kind: 'restaurant', label: r.name, hint: t('Restaurant'), to: `/restaurants/${r.id}` }))
  const dishes = catalog.dishes
    .filter((d) => norm(d.name).includes(q))
    .slice(0, 4)
    .map<Suggestion>((d) => ({
      key: `d-${d.id}`,
      kind: 'dish',
      label: tc(d.name),
      hint: catalog.restaurants.find((r) => r.id === d.restaurantId)?.name ?? t('Gericht'),
      to: { path: `/restaurants/${d.restaurantId}`, query: { search: d.name } },
    }))
  return [...cuisines, ...restaurants, ...dishes]
})

const listId = computed(() => `${props.id}-list`)
const icons = { cuisine: UtensilsCrossed, restaurant: Store, dish: Pizza }

function go(to: RouteLocationRaw) {
  open.value = false
  active.value = -1
  router.push(to)
}

function submit() {
  const picked = suggestions.value[active.value]
  if (picked) return go(picked.to)
  const q = term.value.trim()
  go({ path: '/restaurants', query: q ? { q } : {} })
}

function onKey(e: KeyboardEvent) {
  const count = suggestions.value.length
  if (e.key === 'ArrowDown' && count) {
    e.preventDefault()
    open.value = true
    active.value = (active.value + 1) % count
  } else if (e.key === 'ArrowUp' && count) {
    e.preventDefault()
    active.value = (active.value - 1 + count) % count
  } else if (e.key === 'Escape') {
    open.value = false
    active.value = -1
  }
}
</script>

<template>
  <form class="relative" role="search" @submit.prevent="submit">
    <label :for="id" class="sr-only">{{ $t('Restaurants, Küchen und Gerichte suchen') }}</label>
    <Search class="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-text-muted" aria-hidden="true" />
    <input
      :id="id"
      v-model="term"
      type="search"
      role="combobox"
      autocomplete="off"
      aria-autocomplete="list"
      :aria-expanded="open && suggestions.length > 0"
      :aria-controls="listId"
      :aria-activedescendant="active >= 0 ? `${id}-opt-${active}` : undefined"
      :placeholder="placeholder"
      class="w-full rounded-full border border-border-strong bg-surface pl-11 pr-4 outline-none focus:border-cta"
      :class="large ? 'h-14 text-base' : 'h-11 text-sm'"
      @input="open = true; active = -1"
      @focus="open = true"
      @blur="open = false"
      @keydown="onKey"
    />
    <ul
      v-show="open && suggestions.length"
      :id="listId"
      role="listbox"
      :aria-label="$t('Suchvorschläge')"
      class="absolute inset-x-0 top-full z-30 mt-1 overflow-hidden rounded-2xl border border-border-strong bg-surface text-left shadow-card"
    >
      <li
        v-for="(s, i) in suggestions"
        :id="`${id}-opt-${i}`"
        :key="s.key"
        role="option"
        :aria-selected="i === active"
        class="flex min-h-11 cursor-pointer items-center gap-3 px-4 py-2 text-sm"
        :class="i === active ? 'bg-primary-light' : 'hover:bg-surface-2'"
        @mousedown.prevent="go(s.to)"
      >
        <component :is="icons[s.kind]" class="size-4 shrink-0 text-text-secondary" aria-hidden="true" />
        <span class="flex-1 font-medium text-text-primary">{{ s.label }}</span>
        <span class="text-xs text-text-secondary">{{ s.hint }}</span>
      </li>
    </ul>
  </form>
</template>
