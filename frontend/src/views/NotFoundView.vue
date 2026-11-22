<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <div class="py-20 text-center">
    <h1 class="text-2xl font-bold text-secondary">{{ $t('Seite nicht gefunden') }}</h1>
    <RouterLink to="/" class="mt-4 inline-block font-semibold text-cta hover:text-cta-hover">
      {{ $t('Zurück zur Startseite') }}
    </RouterLink>
  </div>
</template>
