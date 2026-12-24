<script setup lang="ts">
import { computed } from 'vue'
import { formatPrice } from '@/utils/format'

/** Zeigt, wie viel bis zum Mindestbestellwert fehlt, damit die Kasse nicht erst am Ende scheitert. */
const props = defineProps<{ minOrder: number; subtotal: number; missing: number }>()
const percent = computed(() => (props.minOrder > 0 ? Math.min(100, Math.round((props.subtotal / props.minOrder) * 100)) : 100))
</script>

<template>
  <div v-if="missing > 0" class="rounded-xl bg-warning/10 p-3 text-sm text-warning">
    <p>{{ $t('Noch {missing} bis zum Mindestbestellwert von {minOrder}', { missing: formatPrice(missing), minOrder: formatPrice(minOrder) }) }}</p>
    <div
      class="mt-2 h-2 overflow-hidden rounded-full bg-border-strong/30"
      role="progressbar"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-label="$t('Fortschritt zum Mindestbestellwert')"
    >
      <div class="h-full rounded-full bg-warning transition-all" :style="{ width: `${percent}%` }" />
    </div>
  </div>
</template>
