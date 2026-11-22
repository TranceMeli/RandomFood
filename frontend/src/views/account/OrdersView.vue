<script setup lang="ts">
import OrdersPanel from '@/components/orders/OrdersPanel.vue'
</script>

<template>
  <section aria-labelledby="orders-heading">
    <h2 id="orders-heading" class="mb-3 text-lg font-bold text-secondary">{{ $t('Bestellhistorie') }}</h2>
    <OrdersPanel scope="mine" />
  </section>
</template>
