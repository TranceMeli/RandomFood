<script setup lang="ts">
import { List, Map as MapIcon, Search } from '@lucide/vue'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import EmptyState from '@/components/common/EmptyState.vue'
import AppButton from '@/components/common/AppButton.vue'
import RestaurantCard from '@/components/restaurants/RestaurantCard.vue'
import RestaurantMap from '@/components/restaurants/RestaurantMap.vue'
import { catalog, cuisines, getCuisine } from '@/data/catalog'
import { useFavoritesStore } from '@/stores/favorites'

type Sort = 'rating' | 'eta' | 'fee'

const route = useRoute()
const router = useRouter()
const favorites = useFavoritesStore()
const query = ref(String(route.query.q ?? ''))
const cuisineId = ref(String(route.query.cuisine ?? ''))
const sort = ref<Sort>('rating')
const veggieOnly = ref(false)
const freeDelivery = ref(false)
const openNow = ref(false)
const topRated = ref(false)
const fast = ref(false)
const withFavorites = ref(false)
// Liste oder Karte steht in der URL (?view=map), damit Neuladen und Zurück-Taste dieselbe Ansicht zeigen.
const view = computed<'list' | 'map'>(() => (route.query.view === 'map' ? 'map' : 'list'))
const setView = (next: 'list' | 'map') => router.replace({ query: { ...route.query, view: next === 'map' ? 'map' : undefined } })
const searchInput = ref<HTMLInputElement | null>(null)

// Die „Suche“-Taste der Tab-Leiste verlinkt mit ?focus=search
onMounted(() => {
  if (route.query.focus === 'search') searchInput.value?.focus()
})

// Die Suche in der Navigationsleiste ändert nur die URL.
watch(
  () => route.query,
  (q) => {
    query.value = String(q.q ?? '')
    cuisineId.value = String(q.cuisine ?? '')
  },
)

const results = computed(() => {
  const term = query.value.trim().toLowerCase()
  const list = catalog.restaurants.filter((r) => {
    if (cuisineId.value && !r.cuisineIds.includes(cuisineId.value)) return false
    if (freeDelivery.value && r.deliveryFee > 0) return false
    if (openNow.value && r.status.isOpen === false) return false
    if (topRated.value && r.rating < 4.5) return false
    if (fast.value && r.etaMax > 40) return false
    if (withFavorites.value && !catalog.dishes.some((d) => d.restaurantId === r.id && favorites.isFavorite(d.id))) return false
    if (veggieOnly.value && !catalog.dishes.some((d) => d.restaurantId === r.id && d.available && d.diet !== 'omnivore')) return false
    if (!term) return true
    const haystack = [r.name, r.description, ...r.cuisineIds.map((id) => getCuisine(id)?.name ?? '')].join(' ').toLowerCase()
    const dishMatch = catalog.dishes.some((d) => d.restaurantId === r.id && d.name.toLowerCase().includes(term))
    return haystack.includes(term) || dishMatch
  })
  const compare: Record<Sort, (a: (typeof list)[number], b: (typeof list)[number]) => number> = {
    rating: (a, b) => b.rating - a.rating,
    eta: (a, b) => a.etaMin - b.etaMin,
    fee: (a, b) => a.deliveryFee - b.deliveryFee,
  }
  return [...list].sort(compare[sort.value])
})

function reset() {
  query.value = ''
  cuisineId.value = ''
  veggieOnly.value = false
  freeDelivery.value = false
  openNow.value = false
  topRated.value = false
  fast.value = false
  withFavorites.value = false
}

const chip = (active: boolean) => [
  'rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors',
  active ? 'border-cta bg-cta text-white' : 'border-border bg-surface text-text-secondary hover:bg-surface-2',
]
</script>

<template>
  <div class="space-y-6">
    <h1 class="text-2xl font-bold text-secondary">{{ $t('Restaurants') }}</h1>

    <div class="space-y-4 rounded-2xl border border-border bg-surface p-4 shadow-card">
      <div class="relative">
        <label for="restaurant-search" class="sr-only">{{ $t('Restaurants und Gerichte suchen') }}</label>
        <Search class="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-text-muted" />
        <input
          id="restaurant-search"
          ref="searchInput"
          v-model="query"
          type="search"
          :placeholder="$t('Restaurant, Küche oder Gericht suchen')"
          class="w-full rounded-full border border-border-strong bg-background py-2.5 pl-11 pr-4 text-sm outline-none focus:border-primary"
        />
      </div>

      <div class="flex flex-wrap gap-2">
        <button type="button" :class="chip(cuisineId === '')" @click="cuisineId = ''">{{ $t('Alle') }}</button>
        <button v-for="c in cuisines" :key="c.id" type="button" :class="chip(cuisineId === c.id)" :aria-pressed="cuisineId === c.id" @click="cuisineId = c.id">
          {{ c.emoji }} {{ $t(c.name) }}
        </button>
      </div>

      <div class="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <label class="flex items-center gap-2"><input v-model="veggieOnly" type="checkbox" class="size-4 accent-primary" /> {{ $t('Mit vegetarischen/veganen Gerichten') }}</label>
        <label class="flex items-center gap-2"><input v-model="freeDelivery" type="checkbox" class="size-4 accent-primary" /> {{ $t('Gratis Lieferung') }}</label>
        <label class="flex items-center gap-2"><input v-model="openNow" type="checkbox" class="size-4 accent-primary" /> {{ $t('Jetzt geöffnet') }}</label>
        <label class="flex items-center gap-2"><input v-model="topRated" type="checkbox" class="size-4 accent-primary" /> {{ $t('Ab 4,5 Sternen') }}</label>
        <label class="flex items-center gap-2"><input v-model="fast" type="checkbox" class="size-4 accent-primary" /> {{ $t('Unter 40 Minuten') }}</label>
        <label class="flex items-center gap-2"><input v-model="withFavorites" type="checkbox" class="size-4 accent-primary" /> {{ $t('Mit meinen Lieblingsgerichten') }}</label>
        <label class="ml-auto flex items-center gap-2">
          {{ $t('Sortieren') }}
          <select v-model="sort" class="rounded-full border border-border-strong bg-surface px-3 py-1.5">
            <option value="rating">{{ $t('Beste Bewertung') }}</option>
            <option value="eta">{{ $t('Schnellste Lieferung') }}</option>
            <option value="fee">{{ $t('Niedrigste Liefergebühr') }}</option>
          </select>
        </label>
      </div>
    </div>

    <div class="flex items-center justify-between gap-3">
      <p class="text-sm text-text-secondary" aria-live="polite">{{ results.length === 1 ? $t('1 Restaurant gefunden') : $t('{length} Restaurants gefunden', { length: results.length }) }}</p>
      <div class="inline-flex overflow-hidden rounded-full border border-border-strong" role="group" :aria-label="$t('Ansicht')">
        <button type="button" :class="['inline-flex items-center gap-1.5 px-4 py-1.5 text-sm font-medium', view === 'list' ? 'bg-cta text-white' : 'bg-surface text-text-secondary hover:bg-surface-2']" :aria-pressed="view === 'list'" @click="setView('list')">
          <List class="size-4" aria-hidden="true" /> {{ $t('Liste') }}
        </button>
        <button type="button" :class="['inline-flex items-center gap-1.5 px-4 py-1.5 text-sm font-medium', view === 'map' ? 'bg-cta text-white' : 'bg-surface text-text-secondary hover:bg-surface-2']" :aria-pressed="view === 'map'" @click="setView('map')">
          <MapIcon class="size-4" aria-hidden="true" /> {{ $t('Karte') }}
        </button>
      </div>
    </div>

    <RestaurantMap v-if="view === 'map' && results.length" :restaurants="results" />
    <div v-if="results.length" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <RestaurantCard v-for="r in results" :key="r.id" :restaurant="r" />
    </div>
    <EmptyState v-else :title="$t('Nichts gefunden')" :text="$t('Versuche einen anderen Suchbegriff oder entferne Filter.')">
      <AppButton variant="secondary" @click="reset">{{ $t('Filter zurücksetzen') }}</AppButton>
    </EmptyState>
  </div>
</template>
