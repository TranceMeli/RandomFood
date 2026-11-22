<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import EmptyState from '@/components/common/EmptyState.vue'
import RestaurantWorkspace from '@/components/manage/RestaurantWorkspace.vue'
import { listRestaurants, type ManagedRestaurant } from '@/services/manageApi'
import { apiErrorMessage } from '@/utils/errors'
import { inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'

const restaurants = ref<ManagedRestaurant[]>([])
const selectedId = ref('')
const loading = ref(true)
const error = ref('')

const selected = computed(() => restaurants.value.find((r) => r.id === selectedId.value))

onMounted(async () => {
  try {
    restaurants.value = await listRestaurants()
    selectedId.value = restaurants.value[0]?.id ?? ''
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
})

function updated(r: ManagedRestaurant) {
  restaurants.value = restaurants.value.map((x) => (x.id === r.id ? r : x))
}
</script>

<template>
  <div class="space-y-5">
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold text-secondary">{{ $t('Restaurant-Dashboard') }}</h1>
        <p class="text-sm text-text-secondary">{{ $t('Bestellungen, Speisekarte und Einstellungen deines Restaurants.') }}</p>
      </div>
      <div v-if="restaurants.length > 1">
        <label for="restaurant-select" class="sr-only">{{ $t('Restaurant wählen') }}</label>
        <select id="restaurant-select" v-model="selectedId" :class="[inputClass, 'w-auto']">
          <option v-for="r in restaurants" :key="r.id" :value="r.id">{{ r.name }}</option>
        </select>
      </div>
    </header>

    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade …')" />
    <EmptyState
      v-else-if="!selected"
      :title="$t('Kein Restaurant zugeordnet')"
      :text="$t('Deinem Konto ist noch kein Restaurant zugewiesen. Bitte wende dich an einen Administrator.')"
    />
    <template v-else>
      <h2 class="text-lg font-bold text-secondary">
        {{ selected.name }}
        <span v-if="!selected.isActive" class="ml-2 rounded-full bg-warning/10 px-2 py-0.5 text-xs font-semibold text-warning">{{ $t('pausiert') }}</span>
      </h2>
      <RestaurantWorkspace :restaurant="selected" @updated="updated" />
    </template>
  </div>
</template>
