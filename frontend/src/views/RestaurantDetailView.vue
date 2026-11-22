<script setup lang="ts">
import { t } from '@/i18n'
import { Bike, Clock, MapPin, Phone, Search, ShoppingBasket } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AlertMessage from '@/components/common/AlertMessage.vue'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import PlaceholderImage from '@/components/common/PlaceholderImage.vue'
import RatingBadge from '@/components/common/RatingBadge.vue'
import MiniCart from '@/components/cart/MiniCart.vue'
import DishCard from '@/components/menu/DishCard.vue'
import DishDetailModal from '@/components/menu/DishDetailModal.vue'
import OpenStatus from '@/components/restaurants/OpenStatus.vue'
import { getCuisine, getDishesOf, getRestaurant } from '@/data/catalog'
import { useCartStore } from '@/stores/cart'
import type { CourseType, Dish } from '@/types'
import { formatPrice } from '@/utils/format'
import { COURSE_LABELS } from '@/utils/labels'
import { inputClass } from '@/utils/ui'

const route = useRoute()
const cart = useCartStore()
const restaurant = computed(() => getRestaurant(String(route.params.id)))
const selectedDish = ref<Dish | null>(null)
// Suchbegriff kann aus der globalen Suche kommen (?search=Pizza).
const search = ref(typeof route.query.search === 'string' ? route.query.search : '')

watch(
  () => route.query.search,
  (value) => (search.value = typeof value === 'string' ? value : ''),
)

const norm = (text: string) => text.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')

const allDishes = computed(() => (restaurant.value ? getDishesOf(restaurant.value.id) : []))
const matches = computed(() => {
  const term = norm(search.value.trim())
  return term ? allDishes.value.filter((d) => norm(d.name).includes(term) || norm(d.description).includes(term)) : allDishes.value
})
const popular = computed(() => allDishes.value.filter((d) => d.popular && d.available))
const searching = computed(() => search.value.trim().length > 0)

const sections = computed(() =>
  (['starter', 'soup', 'main', 'dessert'] as CourseType[])
    .map((course) => ({ course, label: t(COURSE_LABELS[course]), dishes: matches.value.filter((d) => d.course === course) }))
    .filter((s) => s.dishes.length > 0),
)
</script>

<template>
  <EmptyState v-if="!restaurant" page :title="$t('Restaurant nicht gefunden')" :text="$t('Dieses Restaurant gibt es nicht oder nicht mehr.')">
    <AppButton to="/restaurants">{{ $t('Zu allen Restaurants') }}</AppButton>
  </EmptyState>

  <div v-else class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
    <div class="min-w-0 space-y-6">
      <header class="overflow-hidden rounded-3xl border border-border bg-surface shadow-card">
        <div class="h-40 sm:h-52"><PlaceholderImage :hue="restaurant.hue" :emoji="restaurant.emoji" size="lg" /></div>
        <div class="space-y-3 p-5 sm:p-6">
          <div class="flex flex-wrap items-start justify-between gap-2">
            <h1 class="text-2xl font-bold text-secondary">{{ restaurant.name }}</h1>
            <RatingBadge :rating="restaurant.rating" :count="restaurant.reviewCount" />
          </div>
          <p class="text-sm font-medium text-text-secondary">{{ restaurant.cuisineIds.map((id) => $t(getCuisine(id)?.name ?? '')).join(' · ') }}</p>
          <p class="text-base text-text-secondary">{{ $tc(restaurant.description) }}</p>
          <div class="flex flex-wrap gap-x-5 gap-y-2 text-sm text-text-secondary">
            <OpenStatus :status="restaurant.status" />
            <span class="inline-flex items-center gap-1.5"><Clock class="size-4" aria-hidden="true" /> {{ $t('{etaMin}–{etaMax} Min.', { etaMin: restaurant.etaMin, etaMax: restaurant.etaMax }) }}</span>
            <span class="inline-flex items-center gap-1.5"><Bike class="size-4" aria-hidden="true" /> {{ restaurant.deliveryFee === 0 ? $t('Gratis Lieferung') : formatPrice(restaurant.deliveryFee) }}</span>
            <span class="inline-flex items-center gap-1.5"><ShoppingBasket class="size-4" aria-hidden="true" /> {{ $t('Mindestbestellwert {minOrder}', { minOrder: formatPrice(restaurant.minOrder) }) }}</span>
          </div>
          <details class="text-sm text-text-secondary">
            <summary class="cursor-pointer font-semibold text-cta hover:text-cta-hover">{{ $t('Öffnungszeiten und Kontakt') }}</summary>
            <dl class="mt-2 grid gap-x-6 gap-y-0.5 sm:grid-cols-[auto_1fr] sm:justify-start">
              <template v-for="h in restaurant.hours" :key="h.days">
                <dt class="font-semibold text-secondary">{{ $tc(h.days) }}</dt>
                <dd>{{ $tc(h.time) }}</dd>
              </template>
            </dl>
            <p class="mt-2 flex items-center gap-1.5"><MapPin class="size-4" aria-hidden="true" /> {{ restaurant.address }}</p>
            <p v-if="restaurant.phone" class="mt-1 flex items-center gap-1.5">
              <Phone class="size-4" aria-hidden="true" />
              <a :href="`tel:${restaurant.phone.replace(/\s/g, '')}`" class="font-semibold text-cta hover:text-cta-hover">{{ restaurant.phone }}</a>
            </p>
          </details>
        </div>
      </header>

      <AlertMessage v-if="restaurant.status.isOpen === false" variant="warning">
        <strong>{{ $t('Das Restaurant hat gerade geschlossen') }}<template v-if="restaurant.status.nextOpen"> ({{ restaurant.status.nextOpen }})</template>.</strong>
        {{ $t('Du kannst trotzdem für später vorbestellen. Die Wunschzeit wählst du an der Kasse.') }}
      </AlertMessage>
      <AlertMessage v-if="cart.restaurantId && cart.restaurantId !== restaurant.id" variant="info">
        {{ $t('Dein Warenkorb enthält Artikel eines anderen Restaurants. Beim Hinzufügen fragen wir dich, ob du neu beginnen möchtest.') }}
      </AlertMessage>

      <div class="relative">
        <label for="menu-search" class="sr-only">{{ $t('In der Speisekarte suchen') }}</label>
        <Search class="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-text-muted" aria-hidden="true" />
        <input id="menu-search" v-model="search" type="search" :placeholder="$t('In der Speisekarte suchen')" :class="[inputClass, 'rounded-full pl-11']" />
      </div>

      <nav v-if="!searching" class="sticky top-16 z-10 -mx-4 flex gap-2 overflow-x-auto bg-background/95 px-4 py-2 backdrop-blur" :aria-label="$t('Speisekarte')">
        <a v-if="popular.length" href="#popular" class="shrink-0 rounded-full bg-cta px-4 py-2 text-sm font-semibold text-white">{{ $t('Beliebt') }}</a>
        <a
          v-for="s in sections"
          :key="s.course"
          :href="`#${s.course}`"
          class="shrink-0 rounded-full border border-border bg-surface px-4 py-2 text-sm font-medium text-text-secondary hover:bg-surface-2"
        >
          {{ s.label }}
        </a>
      </nav>

      <p v-if="searching" class="text-sm text-text-secondary" aria-live="polite">{{ $t('{length} Treffer für „{search}“', { length: matches.length, search: search }) }}</p>
      <EmptyState v-if="searching && !matches.length" :title="$t('Nichts gefunden')" :text="$t('Versuche einen anderen Begriff.')">
        <AppButton variant="secondary" @click="search = ''">{{ $t('Suche zurücksetzen') }}</AppButton>
      </EmptyState>

      <section v-if="!searching && popular.length" id="popular" class="scroll-mt-32">
        <h2 class="mb-3 text-xl font-bold text-secondary">{{ $t('Beliebt') }}</h2>
        <div class="grid gap-3 xl:grid-cols-2">
          <DishCard v-for="d in popular" :key="`p-${d.id}`" :dish="d" @open="selectedDish = $event" />
        </div>
      </section>

      <section v-for="s in sections" :id="s.course" :key="s.course" class="scroll-mt-32">
        <h2 class="mb-3 text-xl font-bold text-secondary">{{ s.label }}</h2>
        <div class="grid gap-3 xl:grid-cols-2">
          <DishCard v-for="d in s.dishes" :key="d.id" :dish="d" @open="selectedDish = $event" />
        </div>
      </section>
    </div>

    <div class="hidden lg:sticky lg:top-24 lg:block">
      <MiniCart :restaurant-id="restaurant.id" />
    </div>

    <DishDetailModal v-if="selectedDish" :dish="selectedDish" @close="selectedDish = null" />
  </div>
</template>
