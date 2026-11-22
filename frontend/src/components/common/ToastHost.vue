<script setup lang="ts">
import { Check } from '@lucide/vue'
import { useToast } from '@/composables/useToast'

const { toasts } = useToast()
</script>

<template>
  <div class="pointer-events-none fixed inset-x-0 bottom-36 z-50 md:bottom-4 flex flex-col items-center gap-2 px-4" aria-live="polite">
    <div
      v-for="toast in toasts"
      :key="toast.id"
      class="pointer-events-auto flex items-center gap-2 rounded-full bg-dark px-4 py-2.5 text-sm font-medium text-white shadow-lg"
    >
      <Check class="size-4 text-accent" /> {{ toast.message }}
    </div>
  </div>
</template>
