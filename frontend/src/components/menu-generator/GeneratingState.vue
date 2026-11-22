<script setup lang="ts">
import { Dices } from '@lucide/vue'
import { t } from '@/i18n'
import { onBeforeUnmount, onMounted, ref } from 'vue'

defineProps<{ courses: number }>()

const messages = () => [
  t('Speisekarten werden durchgeblättert …'),
  t('Kombinationen werden gewürfelt …'),
  t('Budget wird nachgerechnet …'),
  t('Letzter Feinschliff …'),
]
const index = ref(0)
let timer: ReturnType<typeof setInterval> | undefined

onMounted(() => {
  // Die Texte laufen etwas schneller durch als die Mindestwartezeit des Stores (1,4 s), damit der letzte sichtbar wird.
  timer = setInterval(() => (index.value = Math.min(index.value + 1, 3)), 380)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div class="space-y-4" role="status" aria-live="polite">
    <div class="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-border bg-surface px-6 py-8 text-center">
      <Dices class="size-12 text-cta" style="animation: dice-roll 0.9s ease-in-out infinite" aria-hidden="true" />
      <p class="font-semibold text-secondary">{{ messages()[index] }}</p>
    </div>
    <ul class="space-y-3" aria-hidden="true">
      <li v-for="n in courses" :key="n" class="flex gap-3 rounded-2xl border border-border bg-surface p-3 shadow-card" style="animation: skeleton-pulse 1.1s ease-in-out infinite" :style="{ animationDelay: `${n * 120}ms` }">
        <div class="size-20 shrink-0 rounded-xl bg-surface-2 sm:size-24" />
        <div class="flex-1 space-y-2 pt-1">
          <div class="h-3 w-20 rounded bg-surface-2" />
          <div class="h-4 w-2/3 rounded bg-surface-2" />
          <div class="h-3 w-full rounded bg-surface-2" />
        </div>
      </li>
    </ul>
  </div>
</template>
