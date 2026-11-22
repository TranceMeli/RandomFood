<script setup lang="ts">
import { onMounted, ref } from 'vue'
import StatsCards from '@/components/manage/StatsCards.vue'
import { fetchStats, type Stats } from '@/services/manageApi'
import type { OrderStatus } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { ORDER_STATUS_LABELS } from '@/utils/labels'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'

const stats = ref<Stats | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    stats.value = await fetchStats()
  } catch (e) {
    error.value = apiErrorMessage(e)
  }
})
</script>

<template>
  <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
  <LoadingBlock v-else-if="!stats" :label="$t('Lade Kennzahlen …')" />
  <div v-else class="space-y-5">
    <StatsCards :stats="stats" />
    <section class="rounded-2xl border border-border bg-surface p-5 shadow-card">
      <h2 class="mb-3 font-bold text-secondary">{{ $t('Bestellungen nach Status') }}</h2>
      <ul class="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <li v-for="(n, s) in stats.ordersByStatus" :key="s" class="flex justify-between rounded-xl bg-surface-2 px-3 py-2 text-sm">
          <span>{{ $t(ORDER_STATUS_LABELS[s as OrderStatus]) }}</span><strong>{{ n }}</strong>
        </li>
      </ul>
      <p class="mt-3 text-xs text-text-muted">{{ $t('{restaurants} Restaurants · {menuItems} Gerichte', { restaurants: stats.restaurants, menuItems: stats.menuItems }) }}</p>
    </section>
  </div>
</template>
