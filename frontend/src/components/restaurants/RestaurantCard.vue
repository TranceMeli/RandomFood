<script setup lang="ts">
import { Bike, Clock } from '@lucide/vue'
import { RouterLink } from 'vue-router'
import PlaceholderImage from '@/components/common/PlaceholderImage.vue'
import RatingBadge from '@/components/common/RatingBadge.vue'
import OpenStatus from '@/components/restaurants/OpenStatus.vue'
import { getCuisine } from '@/data/catalog'
import type { Restaurant } from '@/types'
import { formatPrice } from '@/utils/format'

defineProps<{ restaurant: Restaurant }>()
</script>

<template>
  <RouterLink
    :to="`/restaurants/${restaurant.id}`"
    class="group block overflow-hidden rounded-2xl border border-border bg-surface shadow-card transition-shadow hover:shadow-md"
  >
    <div class="h-36">
      <PlaceholderImage :hue="restaurant.hue" :emoji="restaurant.emoji" />
    </div>
    <div class="space-y-2 p-4">
      <div class="flex items-start justify-between gap-2">
        <h3 class="font-bold text-secondary group-hover:text-cta">{{ restaurant.name }}</h3>
        <RatingBadge :rating="restaurant.rating" :count="restaurant.reviewCount" />
      </div>
      <p class="text-sm text-text-secondary">
        {{ restaurant.cuisineIds.map((id) => $t(getCuisine(id)?.name ?? '')).join(' · ') }}
      </p>
      <p v-if="restaurant.status.isOpen !== null" class="text-sm"><OpenStatus :status="restaurant.status" /></p>
      <div class="flex flex-wrap gap-x-4 gap-y-1 text-sm text-text-secondary">
        <span class="inline-flex items-center gap-1"><Clock class="size-3.5" /> {{ $t('{etaMin}–{etaMax} Min.', { etaMin: restaurant.etaMin, etaMax: restaurant.etaMax }) }}</span>
        <span class="inline-flex items-center gap-1">
          <Bike class="size-3.5" />
          {{ restaurant.deliveryFee === 0 ? $t('Gratis Lieferung') : formatPrice(restaurant.deliveryFee) }}
        </span>
        <span>{{ $t('Mind. {minOrder}', { minOrder: formatPrice(restaurant.minOrder) }) }}</span>
      </div>
    </div>
  </RouterLink>
</template>
