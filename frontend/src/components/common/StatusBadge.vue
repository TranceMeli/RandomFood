<script setup lang="ts">
import { Bike, ChefHat, CircleCheck, CircleX, Clock, PackageCheck } from '@lucide/vue'
import { computed } from 'vue'
import type { OrderStatus } from '@/types'
import { ORDER_STATUS_LABELS } from '@/utils/labels'

/** Bestellstatus als Text plus Symbol, damit er auch ohne Farbwahrnehmung lesbar ist. */
const props = defineProps<{ status: OrderStatus }>()

const config = computed(
  () =>
    ({
      pending: { icon: Clock, classes: 'bg-primary-light text-cta' },
      confirmed: { icon: CircleCheck, classes: 'bg-info/10 text-info' },
      preparing: { icon: ChefHat, classes: 'bg-info/10 text-info' },
      ready: { icon: PackageCheck, classes: 'bg-info/10 text-info' },
      on_the_way: { icon: Bike, classes: 'bg-info/10 text-info' },
      delivered: { icon: CircleCheck, classes: 'bg-success/10 text-success' },
      cancelled: { icon: CircleX, classes: 'bg-danger/10 text-danger' },
    })[props.status],
)
</script>

<template>
  <span class="inline-flex items-center gap-1.5 rounded-full px-3 py-0.5 text-sm font-semibold" :class="config.classes">
    <component :is="config.icon" class="size-4" aria-hidden="true" />
    {{ $t(ORDER_STATUS_LABELS[status]) }}
  </span>
</template>
