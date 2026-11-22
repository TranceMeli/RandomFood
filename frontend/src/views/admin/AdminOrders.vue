<script setup lang="ts">
import OrdersPanel from '@/components/orders/OrdersPanel.vue'
</script>

<template>
  <section aria-labelledby="admin-orders-heading">
    <h2 id="admin-orders-heading" class="mb-3 text-lg font-bold text-secondary">{{ $t('Alle Bestellungen') }}</h2>
    <OrdersPanel scope="all" manage />
  </section>
</template>
