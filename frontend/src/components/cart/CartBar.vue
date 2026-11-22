<script setup lang="ts">
import { ChevronRight, ShoppingBag } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useCartStore } from '@/stores/cart'
import { formatPrice } from '@/utils/format'

/** Fixierte Warenkorb-Leiste (nur Mobil) mit Artikelanzahl und Summe; verschwindet auf Seiten, die den Warenkorb selbst zeigen. */
const cart = useCartStore()
const route = useRoute()

const visible = computed(() => !cart.isEmpty && !['/cart', '/checkout', '/login'].includes(route.path) && !route.path.startsWith('/orders'))
</script>

<template>
  <RouterLink
    v-if="visible"
    to="/cart"
    class="fixed inset-x-3 bottom-[4.25rem] z-30 flex min-h-14 items-center gap-3 rounded-2xl bg-cta px-4 text-base font-semibold text-white shadow-lg hover:bg-cta-hover md:hidden"
  >
    <ShoppingBag class="size-6" aria-hidden="true" />
    <span>{{ $t('Warenkorb · {n} Artikel', { n: cart.itemCount }) }}</span>
    <span class="ml-auto" data-testid="cart-bar-total">{{ formatPrice(cart.pricing.total) }}</span>
    <ChevronRight class="size-5" aria-hidden="true" />
  </RouterLink>
</template>
