<script setup lang="ts">
import { intlLocale, t } from '@/i18n'
import { ShoppingBag, Trash2 } from '@lucide/vue'
import { onMounted, ref } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'
import { getRestaurant } from '@/data/catalog'
import { deleteSavedMenu, listSavedMenus, type SavedMenu } from '@/services/menuGeneratorApi'
import { useCartStore } from '@/stores/cart'
import { apiErrorMessage } from '@/utils/errors'
import { formatPrice } from '@/utils/format'
import { COURSE_LABELS } from '@/utils/labels'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import { useConfirm } from '@/composables/useConfirm'

const { show } = useToast()
const { confirm } = useConfirm()
const cart = useCartStore()
const menus = ref<SavedMenu[]>([])
const loading = ref(true)
const error = ref('')

async function load() {
  try {
    menus.value = await listSavedMenus()
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
}

async function remove(m: SavedMenu) {
  if (!(await confirm({ title: t('Menü löschen?'), message: t('Das gespeicherte Menü wird entfernt.'), confirmLabel: t('Menü löschen'), danger: true }))) return
  try {
    await deleteSavedMenu(m.id)
    menus.value = menus.value.filter((x) => x.id !== m.id)
    show(t('Menü gelöscht'))
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

/** Menü erneut bestellen. Die Preise prüft der Server beim Bestellen; Gerichte, die es nicht mehr gibt, sperren die Aktion. */
const orderable = (m: SavedMenu) => m.items.every((i) => i.dishId !== null)

function addToCart(m: SavedMenu) {
  const added = cart.add({
    key: `menu:${m.items.map((i) => i.dishId).join('+')}`,
    restaurantId: m.restaurantId,
    kind: 'menu',
    name: t('{n}-Gänge-Menü', { n: m.items.length }),
    unitPrice: m.total,
    quantity: 1,
    optionIds: [],
    optionNames: [],
    note: '',
    menuDishIds: m.items.map((i) => i.dishId as string),
    components: m.items.map((i) => ({ course: i.course, dishId: i.dishId ?? undefined, name: i.name, price: i.price })),
  })
  if (added) show(t('Menü zum Warenkorb hinzugefügt'))
}

const date = (iso: string) => new Date(iso).toLocaleDateString(intlLocale.value)

onMounted(load)
</script>

<template>
  <section aria-labelledby="menus-heading">
    <h2 id="menus-heading" class="mb-3 text-lg font-bold text-secondary">{{ $t('Gespeicherte Menüs') }}</h2>
    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade Menüs …')" />
    <EmptyState v-else-if="!menus.length" :title="$t('Noch keine gespeicherten Menüs')" :text="$t('Im Menügenerator kannst du ein Menü mit „Menü speichern“ merken.')">
      <AppButton to="/menu-generator">{{ $t('Zum Menügenerator') }}</AppButton>
    </EmptyState>

    <ul v-else class="grid gap-4 md:grid-cols-2">
      <li v-for="m in menus" :key="m.id" class="rounded-2xl border border-border bg-surface p-4 shadow-card">
        <div class="flex items-start justify-between gap-2">
          <div>
            <h3 class="font-bold text-secondary">{{ m.name || getRestaurant(m.restaurantId)?.name || $t('Menü') }}</h3>
            <p class="text-xs text-text-muted">{{ $t('{name} · gespeichert am {createdAt}', { name: getRestaurant(m.restaurantId)?.name, createdAt: date(m.createdAt) }) }}</p>
          </div>
          <p class="font-bold">{{ formatPrice(m.total) }}</p>
        </div>
        <ul class="mt-2 space-y-0.5 text-sm text-text-secondary">
          <li v-for="i in m.items" :key="i.course"><span class="text-text-muted">{{ $t(COURSE_LABELS[i.course]) }}:</span> {{ $tc(i.name) }}</li>
        </ul>
        <p v-if="!orderable(m)" class="mt-2 text-xs text-warning">{{ $t('Ein Gericht dieses Menüs gibt es nicht mehr.') }}</p>
        <div class="mt-3 flex gap-2">
          <AppButton size="sm" :disabled="!orderable(m)" @click="addToCart(m)"><ShoppingBag class="size-4" /> {{ $t('In den Warenkorb') }}</AppButton>
          <AppButton size="sm" variant="ghost" :aria-label="t('Menü löschen')" @click="remove(m)"><Trash2 class="size-4" /> {{ $t('Löschen') }}</AppButton>
        </div>
      </li>
    </ul>
  </section>
</template>
