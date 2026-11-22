<script setup lang="ts">
/** Ladezustand mit Platzhalterkästen statt einer nackten Textzeile. Respektiert „Bewegung reduzieren“. */
withDefaults(defineProps<{ rows?: number; label?: string }>(), { rows: 3, label: undefined })
</script>

<template>
  <div role="status" aria-live="polite" class="space-y-3 py-2">
    <span class="sr-only">{{ label ?? $t('Lade Inhalte …') }}</span>
    <div
      v-for="n in rows"
      :key="n"
      aria-hidden="true"
      class="h-16 rounded-2xl bg-divider"
      style="animation: skeleton-pulse 1.4s ease-in-out infinite"
      :style="{ animationDelay: `${n * 120}ms` }"
    />
  </div>
</template>
