<script setup lang="ts">
import { computed } from 'vue'
import type { Stats } from '@/services/manageApi'
import { formatPrice } from '@/utils/format'
import { ROLE_LABELS } from '@/utils/labels'

const props = defineProps<{ stats: Stats }>()

const cards = computed(() => [
  { label: 'Offene Bestellungen', value: String(props.stats.ordersOpen), highlight: props.stats.ordersOpen > 0 },
  { label: 'Bestellungen heute', value: String(props.stats.ordersToday) },
  { label: 'Umsatz heute', value: formatPrice(props.stats.revenueToday) },
  { label: 'Umsatz gesamt', value: formatPrice(props.stats.revenueTotal) },
  { label: 'Bestellungen gesamt', value: String(props.stats.ordersTotal) },
  { label: 'Gerichte', value: String(props.stats.menuItems) },
])
</script>

<template>
  <div>
    <dl class="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6" data-testid="stats">
      <div v-for="c in cards" :key="c.label" class="rounded-2xl border bg-surface p-4 shadow-card" :class="c.highlight ? 'border-primary' : 'border-border'">
        <dt class="text-xs text-text-muted">{{ $t(c.label) }}</dt>
        <dd class="mt-1 text-xl font-bold text-secondary">{{ c.value }}</dd>
      </div>
    </dl>
    <p v-if="stats.usersByRole" class="mt-3 text-sm text-text-secondary">
      {{ $t('{usersTotal} Benutzer:', { usersTotal: stats.usersTotal }) }}
      <span v-for="(n, role) in stats.usersByRole" :key="role" class="mr-3">{{ n }}× {{ $t(ROLE_LABELS[role as keyof typeof ROLE_LABELS]) ?? role }}</span>
    </p>
  </div>
</template>
