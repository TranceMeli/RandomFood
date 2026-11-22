<script setup lang="ts">
import { TriangleAlert, Trash2 } from '@lucide/vue'
import { onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import QuantityStepper from '@/components/common/QuantityStepper.vue'
import { useCartStore } from '@/stores/cart'
import { formatPrice } from '@/utils/format'
import { COURSE_LABELS } from '@/utils/labels'
import AlertMessage from '@/components/common/AlertMessage.vue'

const cart = useCartStore()

onMounted(() => cart.refreshQuote())
</script>

<template>
  <EmptyState v-if="cart.isEmpty" page :title="$t('Dein Warenkorb ist leer')" :text="$t('Stöbere in den Restaurants oder lass dir ein Menü zusammenstellen.')">
    <div class="flex flex-wrap justify-center gap-2">
      <AppButton to="/menu-generator">{{ $t('Menü generieren') }}</AppButton>
      <AppButton to="/restaurants" variant="outline">{{ $t('Restaurants ansehen') }}</AppButton>
    </div>
  </EmptyState>

  <div v-else class="grid items-start gap-6 lg:grid-cols-[1fr_22rem]">
    <section>
      <h1 class="text-2xl font-bold text-secondary">{{ $t('Warenkorb') }}</h1>
      <p class="mt-1 text-sm text-text-secondary">
        <RouterLink :to="`/restaurants/${cart.restaurantId}`" class="font-semibold text-cta hover:text-cta-hover">{{ $t('Bestellung bei {name}', { name: cart.restaurant?.name ?? '' }) }}</RouterLink>
      </p>

      <ul class="mt-4 space-y-3">
        <li v-for="line in cart.lines" :key="line.key" class="rounded-2xl border border-border bg-surface p-4 shadow-card">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <h2 class="font-bold text-secondary">{{ $tc(line.name) }}</h2>
              <p v-if="cart.unavailableKeys.has(line.key)" class="mt-0.5 flex items-center gap-1 text-sm font-semibold text-danger" role="alert">
                <TriangleAlert class="size-4" /> {{ $t('Nicht mehr verfügbar – bitte entfernen') }}
              </p>
              <p v-if="line.optionNames.length" class="text-sm text-text-secondary">{{ line.optionNames.map((n) => $tc(n)).join(', ') }}</p>
              <p v-if="line.note" class="text-sm text-text-secondary">{{ $t('Anmerkung: „{note}“', { note: line.note }) }}</p>
              <ul v-if="line.components" class="mt-1 space-y-0.5 text-sm text-text-secondary">
                <li v-for="c in line.components" :key="c.course" class="flex justify-between gap-4">
                  <span>{{ $t(COURSE_LABELS[c.course]) }}: {{ $tc(c.name) }}</span>
                  <span class="text-text-muted">{{ formatPrice(c.price) }}</span>
                </li>
              </ul>
              <p class="mt-1 text-xs text-text-muted">{{ formatPrice(line.unitPrice) }} {{ line.kind === 'menu' ? $t('pro Person') : $t('pro Stück') }}</p>
            </div>
            <p class="shrink-0 font-bold">{{ formatPrice(line.unitPrice * line.quantity) }}</p>
          </div>
          <div class="mt-3 flex items-center justify-between">
            <QuantityStepper :model-value="line.quantity" :min="1" :label="line.name" @update:model-value="cart.setQuantity(line.key, $event)" />
            <button type="button" class="inline-flex items-center gap-1 text-sm text-text-muted hover:text-danger" :aria-label="`${line.name} entfernen`" @click="cart.remove(line.key)">
              <Trash2 class="size-4" /> {{ $t('Entfernen') }}
            </button>
          </div>
        </li>
      </ul>
      <button type="button" class="mt-4 text-sm text-text-muted underline hover:text-danger" @click="cart.clear()">{{ $t('Warenkorb leeren') }}</button>
    </section>

    <aside class="rounded-2xl border border-border bg-surface p-5 shadow-card lg:sticky lg:top-24">
      <h2 class="font-bold text-secondary">{{ $t('Zusammenfassung') }}</h2>
      <dl class="mt-3 space-y-1.5 text-sm">
        <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Zwischensumme') }}</dt><dd>{{ formatPrice(cart.pricing.subtotal) }}</dd></div>
        <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Lieferkosten') }}</dt><dd>{{ cart.pricing.deliveryFee === 0 ? $t('Gratis') : formatPrice(cart.pricing.deliveryFee) }}</dd></div>
        <div class="flex justify-between border-t border-divider pt-2 text-base font-bold text-secondary"><dt>{{ $t('Gesamt') }}</dt><dd>{{ formatPrice(cart.pricing.total) }}</dd></div>
      </dl>
      <AlertMessage v-if="cart.pricing.missingForMinOrder > 0" variant="warning" class="mt-3">
        {{ $t('Mindestbestellwert {minOrder}: Dir fehlen noch {missingForMinOrder}.', { minOrder: formatPrice(cart.restaurant?.minOrder ?? 0), missingForMinOrder: formatPrice(cart.pricing.missingForMinOrder) }) }}
      </AlertMessage>
      <AlertMessage v-if="cart.quoteError" variant="danger" class="mt-3">
        {{ cart.quoteError }} <button type="button" class="font-semibold underline" @click="cart.clear()">{{ $t('Warenkorb leeren') }}</button>
      </AlertMessage>
      <AppButton v-if="cart.canCheckout" to="/checkout" size="lg" class="mt-4 w-full">{{ $t('Zur Kasse') }}</AppButton>
      <AppButton v-else size="lg" class="mt-4 w-full" disabled>{{ $t('Zur Kasse') }}</AppButton>
    </aside>
  </div>
</template>
