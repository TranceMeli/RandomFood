<script setup lang="ts">
import { Leaf, Sprout } from '@lucide/vue'
import type { DishDiet } from '@/types'

defineProps<{ diet: DishDiet }>()
</script>

<template>
  <span
    v-if="diet === 'vegan'"
    class="inline-flex items-center gap-1 rounded-full bg-success/10 px-2 py-0.5 text-xs font-semibold text-success"
  >
    <Sprout class="size-3.5" /> {{ $t('Vegan') }}
  </span>
  <span
    v-else-if="diet === 'vegetarian'"
    class="inline-flex items-center gap-1 rounded-full bg-success/10 px-2 py-0.5 text-xs font-semibold text-success"
  >
    <Leaf class="size-3.5" /> {{ $t('Vegetarisch') }}
  </span>
</template>
