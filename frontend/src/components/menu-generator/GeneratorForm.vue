<script setup lang="ts">
import { Dices, X } from '@lucide/vue'
import AppButton from '@/components/common/AppButton.vue'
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
  <form class="space-y-6 rounded-2xl border border-border bg-surface p-5 shadow-card" @submit.prevent="emit('submit')">
    <fieldset>
      <legend class="mb-2 text-sm font-bold text-secondary">{{ $t('Küche') }}</legend>
      <div class="flex flex-wrap gap-2">
        <button type="button" :class="chip(generator.settings.cuisineId === null)" :aria-pressed="generator.settings.cuisineId === null" @click="generator.settings.cuisineId = null">
          🎲 {{ $t('Überrasch mich') }}
        </button>
        <button
          v-for="c in cuisines"
          :key="c.id"
          type="button"
          :class="chip(generator.settings.cuisineId === c.id)"
          :aria-pressed="generator.settings.cuisineId === c.id"
          @click="generator.settings.cuisineId = c.id"
        >
          {{ c.emoji }} {{ $t(c.name) }}
        </button>
      </div>
    </fieldset>

    <div class="grid gap-6 sm:grid-cols-2">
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

    <div>
      <label for="budget" class="mb-2 flex items-center justify-between text-sm font-bold text-secondary">
        {{ $t('Budget pro Person') }}
        <span class="rounded-full bg-primary-light px-3 py-0.5 text-cta">{{ $t('bis {price}', { price: formatPrice(generator.settings.maxBudget) }) }}</span>
      </label>
      <input id="budget" v-model.number="generator.settings.maxBudget" type="range" min="10" max="60" step="1" class="w-full accent-primary" />
      <p class="mt-1 text-xs text-text-muted">{{ $t('Gilt für den Menüpreis. Lieferkosten kommen separat dazu.') }}</p>
    </div>

    <fieldset>
      <legend class="mb-1 text-sm font-bold text-secondary">{{ $t('Allergene ausschließen') }}</legend>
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

    <div v-if="generator.settings.excludedDishIds.length">
      <p class="mb-2 text-sm font-bold text-secondary">{{ $t('Ausgeschlossene Gerichte') }}</p>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="id in generator.settings.excludedDishIds"
          :key="id"
          type="button"
          class="inline-flex items-center gap-1 rounded-full bg-surface-2 px-3 py-1 text-sm text-text-secondary hover:bg-primary-light"
          :aria-label="$t('{name} wieder zulassen', { name: getDish(id)?.name ?? id })"
          @click="generator.includeDish(id)"
        >
          {{ getDish(id)?.name ?? id }} <X class="size-3.5" />
        </button>
      </div>
    </div>

    <AppButton type="submit" size="lg" class="w-full sm:w-auto" :disabled="generator.busy">
      <Dices class="size-5" /> {{ generator.busy ? $t('Wird zusammengestellt …') : $t('Menü generieren') }}
    </AppButton>
  </form>
</template>
