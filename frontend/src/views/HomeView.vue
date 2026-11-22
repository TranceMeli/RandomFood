<script setup lang="ts">
import { t } from '@/i18n'
import { Dices, RefreshCw } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import SearchBox from '@/components/navigation/SearchBox.vue'
import PlaceholderImage from '@/components/common/PlaceholderImage.vue'
import DishCard from '@/components/menu/DishCard.vue'
import DishDetailModal from '@/components/menu/DishDetailModal.vue'
import RestaurantCard from '@/components/restaurants/RestaurantCard.vue'
import { catalog, cuisines, getCuisine, getRestaurant } from '@/data/catalog'
import { fetchSuggestions } from '@/services/menuGeneratorApi'
import { getHealth } from '@/services/api'
import type { Dish } from '@/types'
import { formatPrice } from '@/utils/format'
import { COURSE_EMOJI } from '@/utils/labels'
import { menuTotal, type GeneratedMenu } from '@/utils/menuGenerator'

const popularRestaurants = computed(() => [...catalog.restaurants].sort((a, b) => b.rating - a.rating).slice(0, 4))
const popularDishes = computed(() => catalog.dishes.filter((d) => d.popular && d.available).slice(0, 6))

const suggestions = ref<{ cuisineId: string; menu: GeneratedMenu }[]>([])

async function rollSuggestions() {
  try {
    suggestions.value = await fetchSuggestions(3)
  } catch {
    suggestions.value = []
  }
}

const selectedDish = ref<Dish | null>(null)
const backend = ref<'checking' | 'online' | 'offline'>('checking')
const backendLabel = computed(() => ({ checking: t('prüfe …'), online: t('verbunden'), offline: t('nicht erreichbar') })[backend.value])

onMounted(async () => {
  rollSuggestions()
  try {
    backend.value = (await getHealth()).status === 'ok' ? 'online' : 'offline'
  } catch {
    backend.value = 'offline'
  }
})
</script>

<template>
  <div class="space-y-12">
    <section class="rounded-3xl bg-primary-light px-6 py-12 text-center sm:px-12 sm:py-16">
      <h1 class="text-3xl font-bold text-secondary sm:text-5xl">{{ $t('Keine Ahnung, was du essen willst?') }}</h1>
      <p class="mx-auto mt-4 max-w-xl text-text-secondary">
        {{ $t('Wähle eine Küche, und wir stellen dir ein komplettes Menü aus echten Gerichten zusammen.') }}
      </p>
      <div class="mx-auto mt-6 max-w-lg text-left">
        <SearchBox id="hero-search" large />
      </div>
      <div class="mt-6 flex flex-wrap justify-center gap-2">
        <RouterLink
          v-for="c in cuisines.slice(0, 5)"
          :key="c.id"
          :to="{ path: '/menu-generator', query: { cuisine: c.id } }"
          class="rounded-full border border-border bg-surface px-4 py-2 text-sm font-medium text-text-primary transition-colors hover:border-primary hover:text-cta"
        >
          {{ c.emoji }} {{ $t(c.name) }}
        </RouterLink>
      </div>
      <AppButton to="/menu-generator" size="lg" class="mt-6"><Dices class="size-5" /> {{ $t('Menü generieren') }}</AppButton>
    </section>

    <section aria-labelledby="cuisines-heading">
      <h2 id="cuisines-heading" class="mb-4 text-xl font-bold text-secondary">{{ $t('Kulinarische Richtungen') }}</h2>
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <RouterLink
          v-for="c in cuisines"
          :key="c.id"
          :to="{ path: '/restaurants', query: { cuisine: c.id } }"
          class="flex flex-col items-center gap-1 rounded-2xl border border-border bg-surface p-4 shadow-card transition-shadow hover:shadow-md"
        >
          <span class="text-3xl" aria-hidden="true">{{ c.emoji }}</span>
          <span class="text-sm font-semibold text-secondary">{{ $t(c.name) }}</span>
        </RouterLink>
      </div>
    </section>

    <section aria-labelledby="suggestions-heading">
      <div class="mb-4 flex items-center justify-between">
        <h2 id="suggestions-heading" class="text-xl font-bold text-secondary">{{ $t('Menüvorschläge für dich') }}</h2>
        <AppButton variant="ghost" size="sm" @click="rollSuggestions"><RefreshCw class="size-4" /> {{ $t('Neu würfeln') }}</AppButton>
      </div>
      <div class="grid gap-4 md:grid-cols-3">
        <RouterLink
          v-for="s in suggestions"
          :key="s.cuisineId"
          :to="{ path: '/menu-generator', query: { cuisine: s.cuisineId } }"
          class="block rounded-2xl border border-border bg-surface p-4 shadow-card transition-shadow hover:shadow-md"
        >
          <div class="flex items-center gap-3">
            <div class="size-12 overflow-hidden rounded-xl">
              <PlaceholderImage :hue="getRestaurant(s.menu.restaurantId)?.hue ?? 20" :emoji="getCuisine(s.cuisineId)?.emoji ?? '🍽️'" size="sm" />
            </div>
            <div>
              <p class="font-bold text-secondary">{{ getRestaurant(s.menu.restaurantId)?.name }}</p>
              <p class="text-xs text-text-muted">{{ $t('{name} · {menu} p. P.', { name: $t(getCuisine(s.cuisineId)?.name ?? ''), menu: formatPrice(menuTotal(s.menu)) }) }}</p>
            </div>
          </div>
          <ul class="mt-3 space-y-1 text-sm text-text-secondary">
            <li v-for="slot in s.menu.slots" :key="slot.course" class="flex gap-2">
              <span aria-hidden="true">{{ COURSE_EMOJI[slot.course] }}</span> {{ $tc(slot.dish.name) }}
            </li>
          </ul>
        </RouterLink>
      </div>
    </section>

    <section aria-labelledby="restaurants-heading">
      <div class="mb-4 flex items-center justify-between">
        <h2 id="restaurants-heading" class="text-xl font-bold text-secondary">{{ $t('Beliebte Restaurants') }}</h2>
        <RouterLink to="/restaurants" class="text-sm font-semibold text-cta hover:text-cta-hover">{{ $t('Alle ansehen') }}</RouterLink>
      </div>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <RestaurantCard v-for="r in popularRestaurants" :key="r.id" :restaurant="r" />
      </div>
    </section>

    <section aria-labelledby="dishes-heading">
      <h2 id="dishes-heading" class="mb-4 text-xl font-bold text-secondary">{{ $t('Beliebte Gerichte') }}</h2>
      <div class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <DishCard v-for="d in popularDishes" :key="d.id" :dish="d" show-restaurant @open="selectedDish = $event" />
      </div>
    </section>

    <p class="text-center text-xs text-text-muted" data-testid="backend-status">
      {{ $t('Backend:') }} <span :class="{ 'text-success': backend === 'online', 'text-danger': backend === 'offline' }">{{ backendLabel }}</span>
    </p>

    <DishDetailModal v-if="selectedDish" :dish="selectedDish" @close="selectedDish = null" />
  </div>
</template>
