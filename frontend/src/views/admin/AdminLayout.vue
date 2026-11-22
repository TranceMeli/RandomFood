<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'

const tabs = [
  { to: '/admin', label: 'Übersicht', exact: true },
  { to: '/admin/orders', label: 'Bestellungen' },
  { to: '/admin/restaurants', label: 'Restaurants' },
  { to: '/admin/catalog', label: 'Küchen & Gänge' },
  { to: '/admin/users', label: 'Benutzer' },
]
</script>

<template>
  <div class="space-y-5">
    <header>
      <h1 class="text-2xl font-bold text-secondary">{{ $t('Administratorbereich') }}</h1>
      <p class="text-sm text-text-secondary">{{ $t('Zentrale Verwaltung der Anwendung.') }}</p>
    </header>
    <nav class="flex gap-1 overflow-x-auto border-b border-border" :aria-label="$t('Administration')">
      <RouterLink
        v-for="t in tabs"
        :key="t.to"
        :to="t.to"
        :exact-active-class="t.exact ? 'border-primary text-cta' : ''"
        :active-class="t.exact ? '' : 'border-primary text-cta'"
        class="shrink-0 border-b-2 border-transparent px-4 py-2.5 text-sm font-semibold text-text-secondary hover:text-text-primary"
      >
        {{ $t(t.label) }}
      </RouterLink>
    </nav>
    <RouterView />
  </div>
</template>
