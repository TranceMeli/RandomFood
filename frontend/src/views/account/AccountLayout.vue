<script setup lang="ts">
import { LayoutDashboard, Shield } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ROLE_LABELS } from '@/utils/labels'

const auth = useAuthStore()

const tabs = [
  { to: '/account', label: 'Profil', exact: true },
  { to: '/account/orders', label: 'Bestellungen' },
  { to: '/account/addresses', label: 'Adressen' },
  { to: '/account/favorites', label: 'Favoriten' },
  { to: '/account/menus', label: 'Gespeicherte Menüs' },
]

const dashboard = computed(() => {
  const role = auth.user?.role
  if (role === 'admin') return { to: '/admin', label: 'Administratorbereich', icon: Shield }
  if (role === 'restaurant') return { to: '/restaurant', label: 'Restaurant-Dashboard', icon: LayoutDashboard }
  return null
})
</script>

<template>
  <div v-if="auth.user" class="space-y-6">
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold text-secondary">{{ $t('Mein Konto') }}</h1>
        <p class="text-sm text-text-secondary">{{ auth.user.username }} · {{ auth.user.email }} · {{ $t(ROLE_LABELS[auth.user.role]) }}</p>
      </div>
      <RouterLink
        v-if="dashboard"
        :to="dashboard.to"
        class="inline-flex items-center gap-2 rounded-full bg-secondary px-4 py-2 text-sm font-semibold text-white hover:bg-dark"
      >
        <component :is="dashboard.icon" class="size-4" /> {{ $t(dashboard.label) }}
      </RouterLink>
    </header>

    <nav class="flex gap-1 overflow-x-auto border-b border-border" :aria-label="$t('Kontobereich')">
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
