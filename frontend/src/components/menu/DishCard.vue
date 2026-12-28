<script setup lang="ts">
import { Heart, Plus } from '@lucide/vue'
import AllergenChips from '@/components/common/AllergenChips.vue'
import DietBadge from '@/components/common/DietBadge.vue'
import PlaceholderImage from '@/components/common/PlaceholderImage.vue'
import { getRestaurant } from '@/data/catalog'
import { useFavoritesStore } from '@/stores/favorites'
import type { Dish } from '@/types'
import { formatPrice } from '@/utils/format'
import { COURSE_EMOJI } from '@/utils/labels'

defineProps<{ dish: Dish; showRestaurant?: boolean }>()
const emit = defineEmits<{ open: [dish: Dish] }>()
const favorites = useFavoritesStore()
</script>

<template>
  <!-- Nicht verfügbare Gerichte werden nur im Bild abgeblendet: Transparenz auf dem Text würde den Kontrast unter 4,5 : 1 drücken. -->
  <article class="flex gap-3 rounded-2xl border border-border bg-surface p-3 shadow-card">
    <button type="button" class="size-24 shrink-0 overflow-hidden rounded-xl" :class="{ 'opacity-50 grayscale': !dish.available }" :aria-label="$t('Details zu {name}', { name: $tc(dish.name) })" @click="emit('open', dish)">
      <PlaceholderImage :hue="getRestaurant(dish.restaurantId)?.hue ?? 20" :emoji="COURSE_EMOJI[dish.course]" size="sm" />
    </button>
    <div class="flex min-w-0 flex-1 flex-col">
      <div class="flex items-start justify-between gap-2">
        <button type="button" class="text-left font-bold text-secondary hover:text-cta" @click="emit('open', dish)">
          {{ $tc(dish.name) }}
        </button>
        <button
          type="button"
          class="shrink-0 text-text-muted hover:text-cta"
          :aria-label="favorites.isFavorite(dish.id) ? $t('Aus Favoriten entfernen') : $t('Zu Favoriten hinzufügen')"
          :aria-pressed="favorites.isFavorite(dish.id)"
          @click="favorites.toggle(dish.id)"
        >
          <Heart class="size-5" :class="favorites.isFavorite(dish.id) ? 'fill-cta text-cta' : ''" />
        </button>
      </div>
      <p v-if="showRestaurant" class="text-xs text-text-muted">{{ getRestaurant(dish.restaurantId)?.name }}</p>
      <p class="mt-0.5 line-clamp-2 text-base text-text-secondary">{{ $tc(dish.description) }}</p>
      <AllergenChips :dish="dish" class="mt-1.5" />
      <div class="mt-auto flex items-center justify-between pt-2">
        <div class="flex items-center gap-2">
          <span class="font-bold text-text-primary">{{ formatPrice(dish.price) }}</span>
          <DietBadge :diet="dish.diet" />
        </div>
        <span v-if="!dish.available" class="text-xs font-semibold text-danger">{{ $t('Nicht verfügbar') }}</span>
        <button
          v-else
          type="button"
          class="grid size-9 place-items-center rounded-full bg-cta text-white transition-colors hover:bg-cta-hover"
          :aria-label="$t('{name} auswählen', { name: $tc(dish.name) })"
          @click="emit('open', dish)"
        >
          <Plus class="size-5" />
        </button>
      </div>
    </div>
  </article>
</template>
