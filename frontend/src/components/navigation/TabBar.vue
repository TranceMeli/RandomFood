<script setup lang="ts">
import { Compass, Heart, Receipt, Search, User } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { guestOrders } from '@/services/guestOrders'
import { t } from '@/i18n'
import { useAuthStore } from '@/stores/auth'

/** Tab-Leiste am unteren Rand (nur Mobil): die wichtigsten Bereiche in Daumen-Reichweite. */
const auth = useAuthStore()
const route = useRoute()

const orders = computed(() => {
  if (auth.isLoggedIn) return '/account/orders'
  const latest = guestOrders.latest()
  return latest ? { path: `/orders/${latest.reference}`, query: { token: latest.token } } : { path: '/login', query: { redirect: '/account/orders' } }
})

const tabs = computed(() => [
  { label: t('Entdecken'), icon: Compass, to: '/', active: route.path === '/' || route.path.startsWith('/menu-generator') },
  { label: t('Suche'), icon: Search, to: { path: '/restaurants', query: { focus: 'search' } }, active: route.path.startsWith('/restaurants') },
  { label: t('Bestellungen'), icon: Receipt, to: orders.value, active: route.path.startsWith('/orders') || route.path === '/account/orders' },
  { label: t('Favoriten'), icon: Heart, to: '/favorites', active: route.path === '/favorites' || route.path === '/account/favorites' },
  { label: t('Profil'), icon: User, to: auth.isLoggedIn ? '/account' : '/login', active: ['/account', '/login'].includes(route.path) },
])
</script>

<template>
  <nav class="fixed inset-x-0 bottom-0 z-30 border-t border-border bg-surface md:hidden" :aria-label="$t('Bereiche der App')">
    <ul class="mx-auto flex max-w-lg justify-around">
      <li v-for="tab in tabs" :key="tab.label" class="flex-1">
        <RouterLink
          :to="tab.to"
          class="flex min-h-14 flex-col items-center justify-center gap-0.5 px-1 text-xs font-medium"
          :class="tab.active ? 'text-cta' : 'text-text-secondary'"
          :aria-current="tab.active ? 'page' : undefined"
        >
          <component :is="tab.icon" class="size-6" aria-hidden="true" />
          {{ tab.label }}
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
