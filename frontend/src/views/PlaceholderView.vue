<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <div class="rounded-2xl border border-border bg-surface p-10 text-center shadow-card">
    <h1 class="text-2xl font-bold text-secondary">{{ route.meta.title }}</h1>
    <p class="mt-2 text-text-secondary">{{ $t('Diese Seite folgt in einer späteren Entwicklungsphase.') }}</p>
  </div>
</template>
