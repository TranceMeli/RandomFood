<script setup lang="ts">
import { nextTick, onMounted } from 'vue'
import { RouterView, useRouter } from 'vue-router'
import CartBar from '@/components/cart/CartBar.vue'
import CartConflictDialog from '@/components/cart/CartConflictDialog.vue'
import AppButton from '@/components/common/AppButton.vue'
import ConfirmHost from '@/components/common/ConfirmHost.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import ToastHost from '@/components/common/ToastHost.vue'
import LanguageSwitch from '@/components/navigation/LanguageSwitch.vue'
import NavBar from '@/components/navigation/NavBar.vue'
import TabBar from '@/components/navigation/TabBar.vue'
import { catalog, loadCatalog } from '@/data/catalog'
import { useCartStore } from '@/stores/cart'

const cart = useCartStore()
const router = useRouter()

onMounted(async () => {
  await loadCatalog()
  // Gespeicherten Warenkorb gegen aktuelle Preise und Verfügbarkeit prüfen.
  if (!cart.isEmpty) await cart.refreshQuote()
})

// Nach jedem Seitenwechsel: Fokus in den Inhalt setzen (Screenreader und Tastatur starten oben im neuen
// Inhalt statt in der Navigation) und den Seitentitel aus der Überschrift ableiten.
router.afterEach(async (_to, from) => {
  await nextTick()
  const main = document.getElementById('main')
  const heading = main?.querySelector('h1')?.textContent?.trim()
  document.title = heading ? `${heading} – RandomFood` : 'RandomFood'
  if (from.name) main?.focus({ preventScroll: true })
})
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <a
      href="#main"
      class="sr-only rounded-full bg-dark px-4 py-2 text-sm font-semibold text-white focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50"
    >
      {{ $t('Zum Inhalt springen') }}
    </a>
    <NavBar />
    <main id="main" tabindex="-1" class="mx-auto w-full max-w-6xl flex-1 px-4 py-8 max-md:pb-40">
      <RouterView v-if="catalog.status === 'ready'" />
      <div v-else-if="catalog.status === 'error'" class="py-20 text-center" role="alert">
        <h1 class="text-xl font-bold text-secondary">{{ $t('Daten konnten nicht geladen werden') }}</h1>
        <p class="mx-auto mt-1 text-text-secondary">{{ $t('Der Server ist gerade nicht erreichbar. Prüfe deine Verbindung und versuche es erneut.') }}</p>
        <AppButton class="mt-4" @click="loadCatalog()">{{ $t('Erneut versuchen') }}</AppButton>
      </div>
      <LoadingBlock v-else :label="$t('Lade Restaurants …')" />
    </main>
    <footer class="flex flex-col items-center gap-3 border-t border-divider py-6 text-center text-sm text-text-secondary max-md:pb-24">
      <LanguageSwitch />
      <p>{{ $t('RandomFood – Portfolio-Prototyp mit Testdaten') }}</p>
    </footer>
    <CartBar />
    <TabBar />
    <CartConflictDialog />
    <ConfirmHost />
    <ToastHost />
  </div>
</template>
