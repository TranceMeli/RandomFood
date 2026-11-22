<script setup lang="ts">
import { Star } from '@lucide/vue'
import { intlLocale } from '@/i18n'

defineProps<{ rating: number; count?: number }>()
</script>

<template>
  <span class="inline-flex items-center gap-1 text-sm font-semibold text-text-primary">
    <Star class="size-4 fill-accent text-warning" />
    {{ rating.toLocaleString(intlLocale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) }}
    <span v-if="count" class="font-normal text-text-muted">({{ count }})</span>
  </span>
</template>
