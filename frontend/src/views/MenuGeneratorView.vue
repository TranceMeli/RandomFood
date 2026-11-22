<script setup lang="ts">
import { Dices } from '@lucide/vue'
import { nextTick, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import EmptyState from '@/components/common/EmptyState.vue'
import GeneratingState from '@/components/menu-generator/GeneratingState.vue'
import GeneratorForm from '@/components/menu-generator/GeneratorForm.vue'
import MenuResult from '@/components/menu-generator/MenuResult.vue'
import DishDetailModal from '@/components/menu/DishDetailModal.vue'
import { getCuisine } from '@/data/catalog'
import { useMenuGeneratorStore } from '@/stores/menuGenerator'
import type { Dish } from '@/types'

const route = useRoute()
const generator = useMenuGeneratorStore()
const resultEl = ref<HTMLElement | null>(null)
const selectedDish = ref<Dish | null>(null)

onMounted(() => {
  const cuisine = String(route.query.cuisine ?? '')
  if (getCuisine(cuisine)) generator.settings.cuisineId = cuisine
})

async function submit() {
  await generator.generate()
  await nextTick()
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  resultEl.value?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
}
</script>

<template>
  <div class="space-y-6">
    <header>
      <h1 class="flex items-center gap-2 text-2xl font-bold text-secondary"><Dices class="size-7 text-cta" /> {{ $t('Menügenerator') }}</h1>
      <p class="mt-1 text-text-secondary">{{ $t('Stell deine Wünsche ein – wir kombinieren ein Menü aus den Gerichten eines Restaurants.') }}</p>
    </header>

    <div class="grid items-start gap-6 lg:grid-cols-[1fr_1.1fr]">
      <GeneratorForm @submit="submit" />
      <div ref="resultEl" class="scroll-mt-24">
        <GeneratingState v-if="generator.busy && !generator.menu" :courses="generator.settings.courseCount" />
        <MenuResult v-else-if="generator.menu || generator.failure" @open-dish="selectedDish = $event" />
        <EmptyState v-else :title="$t('Noch kein Menü')" :text="$t('Wähle links deine Einstellungen und klicke auf „Menü generieren“.')" />
      </div>
    </div>

    <DishDetailModal v-if="selectedDish" :dish="selectedDish" :can-order="false" @close="selectedDish = null" />
  </div>
</template>
