<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import MenuEditor from '@/components/manage/MenuEditor.vue'
import RestaurantSettingsForm from '@/components/manage/RestaurantSettingsForm.vue'
import StatsCards from '@/components/manage/StatsCards.vue'
import OrdersPanel from '@/components/orders/OrdersPanel.vue'
import { fetchStats, type ManagedRestaurant, type Stats } from '@/services/manageApi'
import { chipClass } from '@/utils/ui'

const props = defineProps<{ restaurant: ManagedRestaurant; admin?: boolean }>()
const emit = defineEmits<{ updated: [restaurant: ManagedRestaurant] }>()

type Tab = 'orders' | 'menu' | 'settings'
const tab = ref<Tab>('orders')
const stats = ref<Stats | null>(null)
let timer: ReturnType<typeof setInterval> | undefined

async function loadStats() {
  try {
    stats.value = await fetchStats(props.restaurant.id)
  } catch {
    // Kennzahlen sind nur eine Beigabe; Fehler zeigt der jeweilige Tab.
  }
}

onMounted(() => {
  loadStats()
  timer = setInterval(loadStats, 30_000) // neue Bestellungen sollen die Kennzahlen ohne Neuladen verändern
})
onBeforeUnmount(() => clearInterval(timer))
watch(() => props.restaurant.id, loadStats)

const tabs: { id: Tab; label: string }[] = [
  { id: 'orders', label: 'Bestellungen' },
  { id: 'menu', label: 'Speisekarte' },
  { id: 'settings', label: 'Einstellungen' },
]
</script>

<template>
  <div class="space-y-5">
    <StatsCards v-if="stats" :stats="stats" />

    <div class="flex flex-wrap gap-2" role="tablist" :aria-label="$t('Bereich')">
      <button v-for="t in tabs" :key="t.id" type="button" role="tab" :aria-selected="tab === t.id" :class="chipClass(tab === t.id)" @click="tab = t.id; loadStats()">
        {{ $t(t.label) }}
      </button>
    </div>

    <OrdersPanel v-if="tab === 'orders'" :key="restaurant.id" scope="all" :restaurant="restaurant.id" manage />
    <MenuEditor v-else-if="tab === 'menu'" :restaurant="restaurant.id" />
    <RestaurantSettingsForm v-else :restaurant="restaurant" :admin="admin" @updated="emit('updated', $event)" />
  </div>
</template>
