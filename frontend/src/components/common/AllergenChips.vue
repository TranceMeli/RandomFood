<script setup lang="ts">
import { Bean, Egg, Fish, Leaf, Milk, Nut, Shrimp, Sprout, TriangleAlert, Wheat } from '@lucide/vue'
import type { Component } from 'vue'
import type { AllergenId, Dish } from '@/types'
import { ALLERGEN_LABELS } from '@/utils/labels'

/** Allergene direkt an der Gerichtkarte; unvollständige Angaben werden als solche gekennzeichnet, nie als „keine“. */
defineProps<{ dish: Pick<Dish, 'allergens' | 'allergenInfoComplete'> }>()

const ICONS: Record<AllergenId, Component> = {
  gluten: Wheat,
  milk: Milk,
  egg: Egg,
  nuts: Nut,
  fish: Fish,
  shellfish: Shrimp,
  soy: Bean,
  sesame: Sprout,
  celery: Leaf,
}
</script>

<template>
  <ul class="flex flex-wrap gap-1" :aria-label="$t('Allergene')">
    <li v-if="!dish.allergenInfoComplete" class="inline-flex items-center gap-1 rounded-md bg-warning/10 px-1.5 py-0.5 text-xs font-medium text-warning">
      <TriangleAlert class="size-3.5" aria-hidden="true" /> {{ $t('Allergene ungeprüft') }}
    </li>
    <li
      v-for="a in dish.allergens"
      :key="a"
      class="inline-flex items-center gap-1 rounded-md border border-border-strong px-1.5 py-0.5 text-xs text-text-secondary"
    >
      <component :is="ICONS[a]" class="size-3.5" aria-hidden="true" /> {{ $t(ALLERGEN_LABELS[a]) }}
    </li>
  </ul>
</template>
