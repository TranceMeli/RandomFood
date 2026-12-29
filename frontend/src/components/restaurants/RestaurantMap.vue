<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import OpenStatus from '@/components/restaurants/OpenStatus.vue'
import RatingBadge from '@/components/common/RatingBadge.vue'
import type { Restaurant } from '@/types'
import { formatPrice } from '@/utils/format'
import { projectPoints } from '@/utils/mapProjection'

/**
 * Schematische Karte der Restaurants: Die Pins liegen maßstäblich zueinander, es gibt aber keine Straßen
 * und keine Kartenkacheln (kein Fremdserver, keine Weitergabe von Standortdaten). Jeder Pin ist ein Link.
 */
const props = defineProps<{ restaurants: Restaurant[] }>()

const located = computed(() =>
  props.restaurants.flatMap((r) => (r.latitude !== null && r.longitude !== null ? [{ ...r, latitude: r.latitude, longitude: r.longitude }] : [])),
)
const pins = computed(() => projectPoints(located.value))
const withoutLocation = computed(() => props.restaurants.length - located.value.length)
const activeId = ref<string | null>(null)
const active = computed(() => pins.value.find((p) => p.point.id === activeId.value) ?? null)
</script>

<template>
  <section :aria-label="$t('Karte der Restaurants')" class="space-y-3">
    <div class="relative aspect-[16/10] overflow-hidden rounded-2xl border border-border bg-surface-2">
      <svg class="absolute inset-0 size-full text-border" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <pattern id="map-grid" width="10" height="10" patternUnits="userSpaceOnUse">
            <path d="M 10 0 L 0 0 0 10" fill="none" stroke="currentColor" stroke-width="0.25" />
          </pattern>
        </defs>
        <rect width="100" height="100" fill="url(#map-grid)" />
      </svg>

      <RouterLink
        v-for="{ point, x, y } in pins"
        :key="point.id"
        :to="`/restaurants/${point.id}`"
        class="absolute -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-cta px-2.5 py-1 text-xs font-bold text-white shadow-card outline-offset-2 hover:bg-cta-hover focus-visible:outline-2"
        :class="point.status.isOpen === false ? '!bg-text-secondary' : ''"
        :style="{ left: `${x}%`, top: `${y}%` }"
        :aria-label="`${point.name}, ${point.status.isOpen === false ? $t('geschlossen') : $t('geöffnet')}`"
        data-testid="map-pin"
        @mouseenter="activeId = point.id"
        @focus="activeId = point.id"
        @mouseleave="activeId = null"
        @blur="activeId = null"
      >
        {{ point.name }}
      </RouterLink>

      <div
        v-if="active"
        class="pointer-events-none absolute bottom-3 left-3 right-3 rounded-xl border border-border bg-surface p-3 text-sm shadow-card sm:right-auto sm:w-72"
        aria-hidden="true"
      >
        <div class="flex items-start justify-between gap-2">
          <strong class="text-secondary">{{ active.point.name }}</strong>
          <RatingBadge :rating="active.point.rating" :count="active.point.reviewCount" />
        </div>
        <p class="mt-1 text-text-secondary">
          {{ $t('{etaMin}–{etaMax} Min.', { etaMin: active.point.etaMin, etaMax: active.point.etaMax }) }} ·
          {{ active.point.deliveryFee === 0 ? $t('Gratis Lieferung') : formatPrice(active.point.deliveryFee) }} ·
          {{ $t('Mind. {minOrder}', { minOrder: formatPrice(active.point.minOrder) }) }}
        </p>
        <p v-if="active.point.status.isOpen !== null" class="mt-1"><OpenStatus :status="active.point.status" /></p>
      </div>

      <p v-if="!pins.length" class="absolute inset-0 grid place-items-center text-sm text-text-secondary">{{ $t('Keine Restaurants mit Standort für diese Auswahl.') }}</p>
    </div>
    <p class="text-xs text-text-secondary">
      {{ $t('Schematische Karte: Die Abstände stimmen, Straßen werden nicht gezeigt.') }}
      <template v-if="withoutLocation > 0"> {{ withoutLocation === 1 ? $t('1 Restaurant ohne Standort steht nur in der Liste.') : $t('{n} Restaurants ohne Standort stehen nur in der Liste.', { n: withoutLocation }) }}</template>
    </p>
  </section>
</template>
