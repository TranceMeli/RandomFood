<script setup lang="ts">
import { ShoppingBag, Trash2 } from '@lucide/vue'
import { onMounted } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import MinOrderProgress from '@/components/cart/MinOrderProgress.vue'
import QuantityStepper from '@/components/common/QuantityStepper.vue'
import { useCartStore } from '@/stores/cart'
import { formatPrice } from '@/utils/format'

/** Warenkorb neben der Speisekarte (Desktop): Mengen ändern und entfernen, ohne die Seite zu verlassen. */
defineProps<{ restaurantId: string }>()
const cart = useCartStore()

onMounted(() => cart.refreshQuote())
</script>

<template>
  <aside class="rounded-2xl border border-border bg-surface p-4 shadow-card" aria-labelledby="mini-cart-heading">
    <h2 id="mini-cart-heading" class="flex items-center gap-2 text-lg font-bold text-secondary">
      <ShoppingBag class="size-5" aria-hidden="true" /> {{ $t('Dein Warenkorb') }}
    </h2>

    <p v-if="cart.isEmpty" class="mt-3 text-sm text-text-secondary">{{ $t('Noch leer. Wähle links ein Gericht aus.') }}</p>
    <p v-else-if="cart.restaurantId !== restaurantId" class="mt-3 text-sm text-text-secondary">
      {{ $t('Dein Warenkorb enthält Artikel von {name}. Beim Hinzufügen fragen wir, ob du neu beginnen möchtest.', { name: cart.restaurant?.name }) }}
    </p>
    <template v-else>
      <ul class="mt-3 divide-y divide-divider">
        <li v-for="line in cart.lines" :key="line.key" class="py-2.5">
          <div class="flex justify-between gap-2 text-sm">
            <span class="font-semibold text-text-primary">{{ $tc(line.name) }}</span>
            <span class="shrink-0">{{ formatPrice(line.unitPrice * line.quantity) }}</span>
          </div>
          <p v-if="line.optionNames.length || line.note" class="text-xs text-text-secondary">
            {{ [...line.optionNames, line.note && `„${line.note}“`].filter(Boolean).join(', ') }}
          </p>
          <div class="mt-1.5 flex items-center justify-between">
            <QuantityStepper :model-value="line.quantity" :min="1" :label="line.name" @update:model-value="cart.setQuantity(line.key, $event)" />
            <button type="button" class="grid size-11 place-items-center text-text-muted hover:text-danger" :aria-label="$t('{name} entfernen', { name: $tc(line.name) })" @click="cart.remove(line.key)">
              <Trash2 class="size-4" aria-hidden="true" />
            </button>
          </div>
        </li>
      </ul>
      <dl class="mt-2 space-y-1 border-t border-divider pt-3 text-sm">
        <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Zwischensumme') }}</dt><dd>{{ formatPrice(cart.pricing.subtotal) }}</dd></div>
        <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Lieferkosten') }}</dt><dd>{{ cart.pricing.deliveryFee === 0 ? $t('Gratis') : formatPrice(cart.pricing.deliveryFee) }}</dd></div>
        <div class="flex justify-between text-base font-bold text-secondary"><dt>{{ $t('Gesamt') }}</dt><dd>{{ formatPrice(cart.pricing.total) }}</dd></div>
      </dl>
      <MinOrderProgress class="mt-3" :min-order="cart.restaurant?.minOrder ?? 0" :subtotal="cart.pricing.subtotal" :missing="cart.pricing.missingForMinOrder" />
      <AppButton v-if="cart.pricing.missingForMinOrder > 0" size="lg" class="mt-3 w-full" disabled>
        {{ $t('Noch {missing} bis zur Kasse', { missing: formatPrice(cart.pricing.missingForMinOrder) }) }}
      </AppButton>
      <AppButton v-else to="/checkout" size="lg" class="mt-3 w-full">{{ $t('Zur Kasse') }}</AppButton>
    </template>
  </aside>
</template>
