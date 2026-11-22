<script setup lang="ts">
import { t } from '@/i18n'
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import { useToast } from '@/composables/useToast'
import { getCuisine, loadCatalog } from '@/data/catalog'
import { createRestaurant, deleteRestaurant, listRestaurants, type ManagedRestaurant } from '@/services/manageApi'
import { apiErrorMessage } from '@/utils/errors'
import { inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import { useConfirm } from '@/composables/useConfirm'

const { show } = useToast()
const { confirm } = useConfirm()
const restaurants = ref<ManagedRestaurant[]>([])
const loading = ref(true)
const error = ref('')
const newName = ref('')
const createError = ref('')

async function load() {
  try {
    restaurants.value = await listRestaurants()
    error.value = ''
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
}

async function create() {
  createError.value = ''
  try {
    const r = await createRestaurant({ name: newName.value.trim(), isActive: false, deliveryFee: 0, minOrder: 0, etaMin: 30, etaMax: 45, cuisines: [] })
    newName.value = ''
    show(t('{name} angelegt (zunächst deaktiviert)', { name: r.name }))
    await load()
    void loadCatalog({ silent: true })
  } catch (e) {
    createError.value = apiErrorMessage(e)
  }
}

async function remove(r: ManagedRestaurant) {
  if (!(await confirm({ title: t('Restaurant löschen?'), message: t('„{name}“ wird samt Speisekarte gelöscht. Das lässt sich nicht rückgängig machen.', { name: r.name }), confirmLabel: t('Restaurant löschen'), danger: true }))) return
  try {
    await deleteRestaurant(r.id)
    show(t('{name} gelöscht', { name: r.name }))
    await load()
    void loadCatalog({ silent: true })
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

onMounted(load)
</script>

<template>
  <section class="space-y-4" aria-labelledby="rest-heading">
    <h2 id="rest-heading" class="text-lg font-bold text-secondary">{{ $t('Restaurants') }}</h2>

    <form class="flex flex-wrap items-end gap-2 rounded-2xl border border-border bg-surface p-4 shadow-card" @submit.prevent="create">
      <div class="min-w-48 flex-1">
        <label for="new-restaurant" class="mb-1 block text-sm font-medium">{{ $t('Neues Restaurant') }}</label>
        <input id="new-restaurant" v-model="newName" required maxlength="120" :placeholder="$t('Name')" :class="inputClass" />
      </div>
      <AppButton type="submit">{{ $t('Anlegen') }}</AppButton>
      <AlertMessage v-if="createError" variant="danger" class="w-full">{{ createError }}</AlertMessage>
    </form>

    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade Restaurants …')" />
    <ul v-else class="divide-y divide-divider rounded-2xl border border-border bg-surface shadow-card" data-testid="restaurant-list">
      <li v-for="r in restaurants" :key="r.id" class="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
        <div class="min-w-0 flex-1">
          <p class="font-semibold text-secondary">
            {{ r.name }}
            <span v-if="!r.isActive" class="ml-1 rounded-full bg-warning/10 px-2 py-0.5 text-xs font-medium text-warning">{{ $t('deaktiviert') }}</span>
          </p>
          <p class="text-xs text-text-muted">
            {{ $t('{cuisines} · Besitzer: {ownerName}', { cuisines: r.cuisines.map((c) => $t(getCuisine(c)?.name ?? c)).join(' · ') || $t('keine Küche'), ownerName: r.ownerName ?? '–' }) }}
          </p>
        </div>
        <RouterLink :to="`/admin/restaurants/${r.id}`" class="rounded-full bg-primary-light px-3.5 py-1.5 text-sm font-semibold text-cta hover:bg-surface-2">{{ $t('Verwalten') }}</RouterLink>
        <button type="button" class="rounded-full px-3 py-1.5 text-sm text-text-secondary hover:bg-surface-2 hover:text-danger" :aria-label="$t('{name} löschen', { name: r.name })" @click="remove(r)">{{ $t('Löschen') }}</button>
      </li>
    </ul>
  </section>
</template>
