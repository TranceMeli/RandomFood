<script setup lang="ts">
import { Check } from '@lucide/vue'
import { useToast } from '@/composables/useToast'

const { toasts, dismiss } = useToast()

function run(id: number, action: () => void) {
  action()
  dismiss(id)
}
</script>

<template>
  <!-- Mobil über Warenkorb- und Tab-Leiste (bottom-36), damit nichts verdeckt wird; ab md unten mittig. -->
  <div class="pointer-events-none fixed inset-x-0 bottom-36 z-50 flex flex-col items-center gap-2 px-4 md:bottom-4" aria-live="polite">
    <div
      v-for="toast in toasts"
      :key="toast.id"
      class="pointer-events-auto flex items-center gap-2 rounded-full bg-dark px-4 py-2.5 text-sm font-medium text-white shadow-lg"
    >
      <Check class="size-4 text-accent" aria-hidden="true" /> {{ toast.message }}
      <button
        v-if="toast.action"
        type="button"
        class="ml-1 rounded-full px-2 py-0.5 font-semibold text-accent underline hover:text-white"
        @click="run(toast.id, toast.action.run)"
      >
        {{ toast.action.label }}
      </button>
    </div>
  </div>
</template>
