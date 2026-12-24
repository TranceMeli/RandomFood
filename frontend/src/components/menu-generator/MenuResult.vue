<script setup lang="ts">
import { Ban, CircleCheck, Heart, Info, Lock, LockOpen, RefreshCw, ShoppingBag, TriangleAlert, Undo2 } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import AllergenChips from '@/components/common/AllergenChips.vue'
import AppButton from '@/components/common/AppButton.vue'
import DietBadge from '@/components/common/DietBadge.vue'
import OverflowMenu from '@/components/common/OverflowMenu.vue'
import PlaceholderImage from '@/components/common/PlaceholderImage.vue'
import QuantityStepper from '@/components/common/QuantityStepper.vue'
import { getCuisine } from '@/data/catalog'
import { t } from '@/i18n'
import { translateServerMessage } from '@/i18n/serverMessages'
import { useAddToCart } from '@/composables/useAddToCart'
import { useToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { useFavoritesStore } from '@/stores/favorites'
import { useMenuGeneratorStore } from '@/stores/menuGenerator'
import type { Dish } from '@/types'
import { formatPrice, round2 } from '@/utils/format'
import { COURSE_EMOJI, COURSE_LABELS, DIET_FILTER_LABELS } from '@/utils/labels'

const emit = defineEmits<{ 'open-dish': [dish: Dish] }>()
const generator = useMenuGeneratorStore()
const favorites = useFavoritesStore()
const { addGeneratedMenu } = useAddToCart()
const auth = useAuthStore()
const { show } = useToast()

async function saveMenu() {
  try {
    await generator.save('')
    show(t('Menü gespeichert'))
  } catch {
    show(t('Das Menü konnte nicht gespeichert werden.'))
  }
}

const actionButton =
  'inline-flex min-h-9 items-center gap-1.5 rounded-full border border-border-strong px-3 text-sm font-medium text-text-secondary transition-colors hover:bg-surface-2 hover:text-cta disabled:opacity-50'
const menuItem = 'flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-text-primary hover:bg-surface-2 disabled:opacity-50'

/** Fasst zusammen, warum das Menü passt: Einstellungen und Preis gegenüber dem Budget. */
const summaryLine = computed(() => {
  const s = generator.settings
  const cuisine = s.cuisineId ? t(getCuisine(s.cuisineId)?.name ?? '') : t('Beliebige Küche')
  return t('{cuisine} · {diet} · {total} von {budget} pro Person · alle Gerichte verfügbar', {
    cuisine,
    diet: t(DIET_FILTER_LABELS[s.diet]),
    total: formatPrice(generator.total),
    budget: formatPrice(s.maxBudget),
  })
})
</script>

<template>
  <div class="space-y-4">
    <div v-if="generator.failure" role="alert" class="rounded-2xl border border-warning/40 bg-warning/10 p-5">
      <p class="flex items-start gap-2 font-semibold text-warning">
        <TriangleAlert class="mt-0.5 size-5 shrink-0" /> {{ translateServerMessage(generator.failure.message) }}
      </p>
      <p class="mt-3 text-sm font-semibold text-text-primary">{{ $t('Das kannst du tun:') }}</p>
      <ul class="mt-1 list-disc space-y-0.5 pl-5 text-sm text-text-secondary">
        <li v-for="s in generator.failure.suggestions" :key="s">{{ translateServerMessage(s) }}</li>
      </ul>
      <div v-if="generator.menu" class="mt-3 text-sm text-text-secondary">{{ $t('Dein bisheriges Menü bleibt unverändert.') }}</div>
    </div>

    <template v-if="generator.menu && generator.restaurant">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-xl font-bold text-secondary">{{ $t('Dein Menü') }}</h2>
          <p class="text-sm text-text-secondary">
            {{ $t('von') }}
            <RouterLink :to="`/restaurants/${generator.restaurant.id}`" class="font-semibold text-cta hover:text-cta-hover">
              {{ generator.restaurant.name }}
            </RouterLink>
          </p>
        </div>
        <div class="flex items-center gap-2">
          <AppButton v-if="generator.previous" variant="ghost" size="sm" :disabled="generator.busy" @click="generator.undo()">
            <Undo2 class="size-4" aria-hidden="true" /> {{ $t('Rückgängig') }}
          </AppButton>
          <AppButton variant="secondary" size="sm" :disabled="generator.busy" @click="generator.regenerate()"><RefreshCw class="size-4" /> {{ $t('Neu generieren') }}</AppButton>
        </div>
      </div>

      <p v-if="!generator.issues.length" class="flex items-start gap-2 rounded-xl bg-success/10 px-3 py-2 text-sm text-success">
        <CircleCheck class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ summaryLine }}
      </p>

      <ul class="space-y-3">
        <li
          v-for="(slot, i) in generator.menu.slots"
          :key="`${slot.course}-${slot.dish.id}`"
          class="flex gap-3 rounded-2xl border bg-surface p-3 shadow-card transition-opacity"
          :class="[slot.locked ? 'border-primary bg-primary-light/40' : 'border-border', generator.busy && !slot.locked ? 'opacity-50' : '']"
          :style="{ animation: 'fade-up 0.45s ease-out both', animationDelay: `${i * 110}ms` }"
        >
          <div class="size-20 shrink-0 overflow-hidden rounded-xl sm:size-24">
            <PlaceholderImage :hue="generator.restaurant.hue" :emoji="COURSE_EMOJI[slot.course]" size="sm" />
          </div>
          <div class="flex min-w-0 flex-1 flex-col">
            <p class="text-xs font-semibold uppercase tracking-wide text-text-muted">
              {{ $t(COURSE_LABELS[slot.course]) }}<span v-if="slot.locked"> · {{ $t('fixiert') }}</span>
            </p>
            <h3 class="font-bold text-secondary">{{ $tc(slot.dish.name) }}</h3>
            <p class="line-clamp-2 text-sm text-text-secondary">{{ $tc(slot.dish.description) }}</p>
            <div class="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
              <span class="font-bold">{{ formatPrice(slot.dish.price) }}</span>
              <DietBadge :diet="slot.dish.diet" />
              <AllergenChips :dish="slot.dish" />
            </div>
            <div class="mt-auto flex flex-wrap items-center justify-end gap-1.5 pt-2">
              <button
                type="button"
                :class="[actionButton, slot.locked ? 'border-cta text-cta' : '']"
                :aria-label="slot.locked ? $t('{course} entsperren', { course: $t(COURSE_LABELS[slot.course]) }) : $t('{course} fixieren', { course: $t(COURSE_LABELS[slot.course]) })"
                :aria-pressed="slot.locked"
                @click="generator.toggleLock(slot.course)"
              >
                <Lock v-if="slot.locked" class="size-4" aria-hidden="true" />
                <LockOpen v-else class="size-4" aria-hidden="true" />
                {{ slot.locked ? $t('Fixiert') : $t('Fixieren') }}
              </button>
              <button
                type="button"
                :class="actionButton"
                :disabled="generator.busy"
                :aria-label="$t('{course} austauschen', { course: $t(COURSE_LABELS[slot.course]) })"
                @click="generator.swap(slot.course)"
              >
                <RefreshCw class="size-4" aria-hidden="true" /> {{ $t('Tauschen') }}
              </button>
              <OverflowMenu :label="$t('Weitere Aktionen für {name}', { name: $tc(slot.dish.name) })">
                <button type="button" role="menuitem" :class="menuItem" :aria-label="$t('Details zu {name}', { name: $tc(slot.dish.name) })" @click="emit('open-dish', slot.dish)">
                  <Info class="size-4" aria-hidden="true" /> {{ $t('Details ansehen') }}
                </button>
                <button type="button" role="menuitem" :class="menuItem" @click="favorites.toggle(slot.dish.id)">
                  <Heart class="size-4" :class="favorites.isFavorite(slot.dish.id) ? 'fill-cta text-cta' : ''" aria-hidden="true" />
                  {{ favorites.isFavorite(slot.dish.id) ? $t('Aus Favoriten entfernen') : $t('Als Favorit speichern') }}
                </button>
                <button type="button" role="menuitem" :class="menuItem" :disabled="generator.busy" :aria-label="$t('{name} nicht mehr vorschlagen', { name: $tc(slot.dish.name) })" @click="generator.excludeDish(slot.dish.id, slot.course)">
                  <Ban class="size-4" aria-hidden="true" /> {{ $t('Nicht mehr vorschlagen') }}
                </button>
              </OverflowMenu>
            </div>
          </div>
        </li>
      </ul>

      <ul v-if="generator.issues.length" class="space-y-1 rounded-xl bg-warning/10 p-3 text-sm text-warning" role="status">
        <li v-for="issue in generator.issues" :key="issue" class="flex gap-2"><TriangleAlert class="mt-0.5 size-4 shrink-0" /> {{ translateServerMessage(issue) }}</li>
      </ul>

      <div class="rounded-2xl bg-primary-light p-5">
        <dl class="space-y-1 text-sm">
          <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Menüpreis pro Person') }}</dt><dd class="font-bold">{{ formatPrice(generator.total) }}</dd></div>
          <div class="flex justify-between">
            <dt class="text-text-secondary">{{ $t('Liefergebühr') }}</dt>
            <dd>{{ generator.restaurant.deliveryFee === 0 ? $t('Gratis') : formatPrice(generator.restaurant.deliveryFee) }}</dd>
          </div>
          <div class="flex items-center justify-between pt-1">
            <dt class="text-text-secondary">{{ $t('Personen') }}</dt>
            <dd><QuantityStepper v-model="generator.servings" :min="1" :max="10" :label="$t('Personen')" /></dd>
          </div>
          <div class="flex justify-between border-t border-primary/20 pt-2 text-base">
            <dt class="font-bold text-secondary">{{ $t('Gesamt') }}</dt>
            <dd class="font-bold text-secondary">{{ formatPrice(round2(generator.total * generator.servings + generator.restaurant.deliveryFee)) }}</dd>
          </div>
        </dl>
        <AppButton class="mt-4 w-full" size="lg" :disabled="generator.issues.length > 0" @click="addGeneratedMenu"><ShoppingBag class="size-5" /> {{ $t('Menü in den Warenkorb') }}</AppButton>
        <div class="mt-3 text-center text-sm">
          <button v-if="auth.isLoggedIn" type="button" class="font-semibold text-cta hover:text-cta-hover" @click="saveMenu">{{ $t('Menü speichern') }}</button>
          <RouterLink v-else :to="{ path: '/login', query: { redirect: '/menu-generator' } }" class="text-text-secondary underline hover:text-cta">{{ $t('Anmelden, um Menüs zu speichern') }}</RouterLink>
        </div>
      </div>
    </template>
  </div>
</template>
