<script setup lang="ts">
import { Star } from '@lucide/vue'

defineProps<{ rating: number; count?: number }>()
</script>

<template>
  <span class="inline-flex items-center gap-1 text-sm font-semibold text-text-primary">
    <Star class="size-4 fill-accent text-warning" />
    {{ rating.toFixed(1).replace('.', ',') }}
    <span v-if="count" class="font-normal text-text-muted">({{ count }})</span>
  </span>
</template>
