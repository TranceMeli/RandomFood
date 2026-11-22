<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

const props = withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'ghost' | 'outline'
    size?: 'sm' | 'md' | 'lg'
    to?: string
    type?: 'button' | 'submit'
    disabled?: boolean
  }>(),
  { variant: 'primary', size: 'md', type: 'button', to: undefined },
)

const classes = computed(() => [
  'inline-flex items-center justify-center gap-2 rounded-full font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50',
  { sm: 'px-4 py-2 text-sm', md: 'px-5 py-3 text-sm', lg: 'px-7 py-3.5 text-base' }[props.size],
  {
    primary: 'bg-cta text-white hover:bg-cta-hover disabled:hover:bg-cta',
    secondary: 'bg-primary-light text-cta hover:bg-surface-2',
    ghost: 'text-text-primary hover:bg-surface-2',
    outline: 'border border-border-strong bg-surface text-text-primary hover:bg-surface-2',
  }[props.variant],
])
</script>

<template>
  <RouterLink v-if="to" :to="to" :class="classes"><slot /></RouterLink>
  <button v-else :type="type" :disabled="disabled" :class="classes"><slot /></button>
</template>
