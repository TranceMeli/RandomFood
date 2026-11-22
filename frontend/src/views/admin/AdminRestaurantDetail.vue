<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import EmptyState from '@/components/common/EmptyState.vue'
import RestaurantWorkspace from '@/components/manage/RestaurantWorkspace.vue'
import { listRestaurants, type ManagedRestaurant } from '@/services/manageApi'
import { apiErrorMessage } from '@/utils/errors'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'

const route = useRoute()
const restaurants = ref<ManagedRestaurant[]>([])
const loading = ref(true)
const error = ref('')

const restaurant = computed(() => restaurants.value.find((r) => r.id === route.params.slug))

onMounted(async () => {
  try {
    restaurants.value = await listRestaurants()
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
  <div class="space-y-4">
    <RouterLink to="/admin/restaurants" class="inline-flex items-center gap-1 text-sm font-semibold text-cta hover:text-cta-hover"><ArrowLeft class="size-4" /> {{ $t('Alle Restaurants') }}</RouterLink>
    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade …')" />
    <EmptyState v-else-if="!restaurant" :title="$t('Restaurant nicht gefunden')" />
    <template v-else>
      <h2 class="text-xl font-bold text-secondary">{{ restaurant.name }}</h2>
      <RestaurantWorkspace :restaurant="restaurant" admin @updated="updated" />
    </template>
  </div>
</template>
