<script setup lang="ts">
import { Dices, Search, ShoppingBag, User, UtensilsCrossed } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import AddressBar from '@/components/navigation/AddressBar.vue'
import LanguageSwitch from '@/components/navigation/LanguageSwitch.vue'
import SearchBox from '@/components/navigation/SearchBox.vue'
import { t } from '@/i18n'
import { useAuthStore } from '@/stores/auth'
import { useCartStore } from '@/stores/cart'

const auth = useAuthStore()
const cart = useCartStore()

const links = computed(() => [
  { to: '/restaurants', label: t('Restaurants') },
  { to: '/menu-generator', label: t('Menügenerator') },
  ...(auth.user?.role === 'restaurant' ? [{ to: '/restaurant', label: t('Dashboard') }] : []),
  ...(auth.user?.role === 'admin' ? [{ to: '/admin', label: t('Administration') }] : []),
])


// Aktionen in der Kopfzeile: Symbol immer, sichtbare Beschriftung ab breiten Bildschirmen.
const action =
  'relative inline-flex h-11 min-w-11 items-center justify-center gap-1.5 rounded-full px-2.5 text-sm font-medium text-text-primary hover:bg-surface-2'
</script>

<template>
  <header class="sticky top-0 z-20 border-b border-border bg-surface/95 backdrop-blur">
    <div class="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4">
      <RouterLink to="/" class="flex items-center gap-2 text-lg font-bold text-secondary">
        <span class="grid size-9 place-items-center rounded-full bg-primary text-white" aria-hidden="true">
          <UtensilsCrossed class="size-5" />
        </span>
        <span class="hidden sm:inline">RandomFood</span>
      </RouterLink>

      <nav class="hidden items-center gap-1 md:flex" :aria-label="$t('Hauptnavigation')">
        <RouterLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="rounded-full px-4 py-2.5 text-sm font-medium text-text-secondary transition-colors hover:bg-surface-2 hover:text-text-primary"
          active-class="!bg-primary-light !text-cta-hover !font-semibold"
        >
          {{ link.label }}
        </RouterLink>
      </nav>

      <div class="relative ml-auto hidden max-w-sm flex-1 lg:block">
        <SearchBox id="nav-search" />
      </div>

      <div class="ml-auto flex items-center gap-0.5 lg:ml-0">
        <LanguageSwitch class="mr-1 hidden sm:inline-flex" />
        <RouterLink to="/restaurants" :class="[action, 'lg:hidden']" :title="$t('Suche')" :aria-label="$t('Suche')">
          <Search class="size-5" aria-hidden="true" />
        </RouterLink>
        <RouterLink to="/menu-generator" :class="[action, 'md:hidden']" :title="$t('Menügenerator')" :aria-label="$t('Menügenerator')">
          <Dices class="size-5" aria-hidden="true" />
        </RouterLink>
        <RouterLink to="/cart" :class="action" :title="$t('Warenkorb')">
          <ShoppingBag class="size-5" aria-hidden="true" />
          <span class="sr-only lg:not-sr-only">{{ $t('Warenkorb') }}</span>
          <span
            v-if="!cart.isEmpty"
            data-testid="cart-count"
            aria-hidden="true"
            class="grid min-w-5 place-items-center rounded-full bg-cta px-1 text-xs font-bold text-white"
          >
            {{ cart.itemCount }}
          </span>
          <span v-if="!cart.isEmpty" class="sr-only">{{ $t('{n} Artikel', { n: cart.itemCount }) }}</span>
        </RouterLink>
        <RouterLink
          :to="auth.isLoggedIn ? '/account' : '/login'"
          :class="action"
          :title="auth.isLoggedIn ? $t('Mein Konto') : $t('Anmelden')"
        >
          <User class="size-5" aria-hidden="true" />
          <template v-if="auth.isLoggedIn">
            <span class="sr-only">{{ $t('Mein Konto') }}:</span>
            <span class="sr-only max-w-28 truncate sm:not-sr-only" data-testid="nav-user">{{ auth.displayName }}</span>
          </template>
          <span v-else class="sr-only lg:not-sr-only">{{ $t('Anmelden') }}</span>
        </RouterLink>
      </div>
    </div>
    <AddressBar />
  </header>
</template>
