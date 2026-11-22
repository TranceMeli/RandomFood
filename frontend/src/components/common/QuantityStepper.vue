<script setup lang="ts">
import { Minus, Plus } from '@lucide/vue'

defineProps<{ modelValue: number; min?: number; max?: number; label?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: number] }>()
</script>

<template>
  <div class="inline-flex items-center rounded-full border border-border-strong bg-surface">
    <button
      type="button"
      class="grid size-8 place-items-center rounded-full text-text-secondary hover:bg-surface-2 disabled:opacity-40"
      :aria-label="$t('{label} verringern', { label: label ?? $t('Menge') })"
      :disabled="modelValue <= (min ?? 0)"
      @click="emit('update:modelValue', modelValue - 1)"
    >
      <Minus class="size-4" />
    </button>
    <span class="w-7 text-center text-sm font-semibold" aria-live="polite">{{ modelValue }}</span>
    <button
      type="button"
      class="grid size-8 place-items-center rounded-full text-text-secondary hover:bg-surface-2 disabled:opacity-40"
      :aria-label="$t('{label} erhöhen', { label: label ?? $t('Menge') })"
      :disabled="modelValue >= (max ?? 20)"
      @click="emit('update:modelValue', modelValue + 1)"
    >
      <Plus class="size-4" />
    </button>
  </div>
</template>
