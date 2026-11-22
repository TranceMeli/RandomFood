<script setup lang="ts">
import { computed, ref } from 'vue'
import EmptyState from '@/components/common/EmptyState.vue'
import AppButton from '@/components/common/AppButton.vue'
import DishCard from '@/components/menu/DishCard.vue'
import DishDetailModal from '@/components/menu/DishDetailModal.vue'
import { catalog } from '@/data/catalog'
import { useFavoritesStore } from '@/stores/favorites'
import type { Dish } from '@/types'

const favorites = useFavoritesStore()
const selected = ref<Dish | null>(null)

// Favoriten, die es nicht mehr im Katalog gibt (z. B. gelöschtes Gericht), werden einfach nicht angezeigt.
const dishes = computed(() => favorites.dishIds.map((id) => catalog.dishes.find((d) => d.id === id)).filter((d): d is Dish => !!d))
</script>

<template>
  <section aria-labelledby="fav-heading">
    <h2 id="fav-heading" class="mb-3 text-lg font-bold text-secondary">{{ $t('Favoriten') }}</h2>
    <EmptyState v-if="!dishes.length" :title="$t('Noch keine Favoriten')" :text="$t('Tippe bei einem Gericht auf das Herz, um es hier zu speichern.')">
      <AppButton to="/restaurants">{{ $t('Restaurants ansehen') }}</AppButton>
    </EmptyState>
    <div v-else class="grid gap-3 lg:grid-cols-2">
      <DishCard v-for="d in dishes" :key="d.id" :dish="d" show-restaurant @open="selected = $event" />
    </div>
    <DishDetailModal v-if="selected" :dish="selected" @close="selected = null" />
  </section>
</template>
