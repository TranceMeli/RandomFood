<script setup lang="ts">
import { ChevronDown, Dices, X } from '@lucide/vue'
import { computed, ref } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import QuantityStepper from '@/components/common/QuantityStepper.vue'
import { cuisines, getDish } from '@/data/catalog'
import { useMenuGeneratorStore } from '@/stores/menuGenerator'
import type { AllergenId, DietFilter } from '@/types'
import { formatPrice } from '@/utils/format'
import { ALLERGEN_LABELS, DIET_FILTER_LABELS } from '@/utils/labels'
import type { CourseCount } from '@/utils/menuGenerator'

const emit = defineEmits<{ submit: [] }>()
const generator = useMenuGeneratorStore()

const diets: DietFilter[] = ['all', 'vegetarian', 'vegan']
const courseCounts: CourseCount[] = [2, 3, 4]
const allergens = Object.keys(ALLERGEN_LABELS) as AllergenId[]

// Nur die ersten Küchen zeigen, der Rest steckt hinter „Mehr“. Eine gewählte Küche bleibt immer sichtbar.
const VISIBLE_CUISINES = 4
const showAllCuisines = ref(cuisines.findIndex((c) => c.id === generator.settings.cuisineId) >= VISIBLE_CUISINES)
const visibleCuisines = computed(() =>
  showAllCuisines.value ? cuisines : cuisines.filter((c, i) => i < VISIBLE_CUISINES || c.id === generator.settings.cuisineId),
)
const hiddenCount = computed(() => cuisines.length - visibleCuisines.value.length)

const allergensOpen = ref(generator.settings.excludedAllergens.length > 0)

function toggleAllergen(id: AllergenId) {
  const list = generator.settings.excludedAllergens
  generator.settings.excludedAllergens = list.includes(id) ? list.filter((a) => a !== id) : [...list, id]
}

const chip = (active: boolean) =>
  [
    'rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors',
    active
      ? 'border-cta bg-cta text-white'
      : 'border-border bg-surface text-text-secondary hover:bg-surface-2',
  ]
</script>

<template>
  <form class="space-y-5 rounded-2xl border border-border bg-surface p-5 pb-0 shadow-card" @submit.prevent="emit('submit')">
    <fieldset>
      <legend class="mb-2 text-sm font-bold text-secondary">{{ $t('Küche') }}</legend>
      <div class="flex flex-wrap gap-2">
        <button type="button" :class="chip(generator.settings.cuisineId === null)" :aria-pressed="generator.settings.cuisineId === null" @click="generator.settings.cuisineId = null">
          🎲 {{ $t('Überrasch mich') }}
        </button>
        <button
          v-for="c in visibleCuisines"
          :key="c.id"
          type="button"
          :class="chip(generator.settings.cuisineId === c.id)"
          :aria-pressed="generator.settings.cuisineId === c.id"
          @click="generator.settings.cuisineId = c.id"
        >
          {{ c.emoji }} {{ $t(c.name) }}
        </button>
        <button v-if="hiddenCount > 0" type="button" :class="chip(false)" @click="showAllCuisines = true">
          {{ $t('+{n} weitere', { n: hiddenCount }) }}
        </button>
        <button v-else-if="showAllCuisines" type="button" :class="chip(false)" @click="showAllCuisines = false">{{ $t('Weniger') }}</button>
      </div>
    </fieldset>

    <div class="grid gap-5 sm:grid-cols-2">
      <fieldset>
        <legend class="mb-2 text-sm font-bold text-secondary">{{ $t('Ernährungsform') }}</legend>
        <div class="flex flex-wrap gap-2">
          <button v-for="d in diets" :key="d" type="button" :class="chip(generator.settings.diet === d)" :aria-pressed="generator.settings.diet === d" @click="generator.settings.diet = d">
            {{ $t(DIET_FILTER_LABELS[d]) }}
          </button>
        </div>
      </fieldset>
      <fieldset>
        <legend class="mb-2 text-sm font-bold text-secondary">{{ $t('Menüumfang') }}</legend>
        <div class="flex flex-wrap gap-2">
          <button v-for="n in courseCounts" :key="n" type="button" :class="chip(generator.settings.courseCount === n)" :aria-pressed="generator.settings.courseCount === n" @click="generator.settings.courseCount = n">
            {{ $t('{n} Gänge', { n }) }}
          </button>
        </div>
      </fieldset>
    </div>

    <div class="grid items-end gap-4 sm:grid-cols-[1fr_auto]">
      <div>
        <label for="budget" class="mb-2 flex items-center justify-between gap-2 text-sm font-bold text-secondary">
          {{ $t('Budget pro Person') }}
          <span class="rounded-full bg-primary-light px-3 py-0.5 text-cta">{{ $t('bis {price}', { price: formatPrice(generator.settings.maxBudget) }) }}</span>
        </label>
        <input id="budget" v-model.number="generator.settings.maxBudget" type="range" min="10" max="60" step="1" class="w-full accent-primary" />
        <p class="mt-1 text-xs text-text-muted">{{ $t('Gilt für den Menüpreis. Lieferkosten kommen separat dazu.') }}</p>
      </div>
      <div>
        <p class="mb-2 text-sm font-bold text-secondary">{{ $t('Personen') }}</p>
        <QuantityStepper v-model="generator.servings" :min="1" :max="10" :label="$t('Personen')" />
      </div>
    </div>

    <div>
      <button
        type="button"
        class="flex w-full items-center justify-between rounded-xl border border-border-strong px-3.5 py-2.5 text-left text-sm font-bold text-secondary"
        :aria-expanded="allergensOpen"
        aria-controls="allergen-panel"
        @click="allergensOpen = !allergensOpen"
      >
        <span>
          {{ $t('Allergene ausschließen') }}
          <span class="font-normal text-text-secondary">
            · {{ generator.settings.excludedAllergens.length ? $t('{n} gewählt', { n: generator.settings.excludedAllergens.length }) : $t('keine') }}
          </span>
        </span>
        <ChevronDown class="size-4 transition-transform" :class="{ 'rotate-180': allergensOpen }" aria-hidden="true" />
      </button>
      <fieldset v-show="allergensOpen" id="allergen-panel" class="mt-3">
        <legend class="sr-only">{{ $t('Allergene ausschließen') }}</legend>
        <p class="mb-2 text-xs text-text-muted">{{ $t('Gerichte mit diesen Allergenen werden nicht vorgeschlagen. Das ist keine Garantie für Allergenfreiheit.') }}</p>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="a in allergens"
            :key="a"
            type="button"
            :class="chip(generator.settings.excludedAllergens.includes(a))"
            :aria-pressed="generator.settings.excludedAllergens.includes(a)"
            @click="toggleAllergen(a)"
          >
            {{ $t(ALLERGEN_LABELS[a]) }}
          </button>
        </div>
      </fieldset>
    </div>

    <div v-if="generator.settings.excludedDishIds.length">
      <p class="mb-2 text-sm font-bold text-secondary">{{ $t('Ausgeschlossene Gerichte') }}</p>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="id in generator.settings.excludedDishIds"
          :key="id"
          type="button"
          class="inline-flex items-center gap-1 rounded-full bg-surface-2 px-3 py-1 text-sm text-text-secondary hover:bg-primary-light"
          :aria-label="$t('{name} wieder zulassen', { name: $tc(getDish(id)?.name ?? id) })"
          @click="generator.includeDish(id)"
        >
          {{ $tc(getDish(id)?.name ?? id) }} <X class="size-3.5" />
        </button>
      </div>
    </div>

    <!-- Bleibt beim Scrollen am unteren Rand der Karte (mobil über der Tab-Leiste), damit die Aktion immer erreichbar ist. -->
    <div class="sticky bottom-0 -mx-5 rounded-b-2xl border-t border-border bg-surface px-5 py-3 max-md:bottom-14">
      <AppButton type="submit" size="lg" class="w-full" :disabled="generator.busy">
        <Dices class="size-5" /> {{ generator.busy ? $t('Wird zusammengestellt …') : $t('Menü generieren') }}
      </AppButton>
    </div>
  </form>
</template>
