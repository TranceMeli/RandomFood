<script setup lang="ts">
import { CircleAlert, CircleCheck, Info, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

/**
 * Meldung mit Symbol: Die Bedeutung steckt nie nur in der Farbe.
 * Fehler sind `role="alert"` (werden sofort vorgelesen), alles andere `role="status"`.
 */
const props = withDefaults(defineProps<{ variant?: 'danger' | 'warning' | 'success' | 'info' }>(), { variant: 'danger' })

const config = computed(
  () =>
    ({
      danger: { classes: 'bg-danger/10 text-danger', icon: CircleAlert, role: 'alert' },
      warning: { classes: 'bg-warning/10 text-warning', icon: TriangleAlert, role: 'status' },
      success: { classes: 'bg-success/10 text-success', icon: CircleCheck, role: 'status' },
      info: { classes: 'bg-info/10 text-info', icon: Info, role: 'status' },
    })[props.variant],
)
</script>

<template>
  <div class="flex items-start gap-2 rounded-xl p-3 text-sm" :class="config.classes" :role="config.role">
    <component :is="config.icon" class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
    <div class="min-w-0"><slot /></div>
  </div>
</template>
