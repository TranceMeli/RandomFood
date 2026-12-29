<script setup lang="ts">
import { formatPrice } from '@/utils/format'

/**
 * Vollständige Preisaufschlüsselung: jede Position einzeln, auch „keine Servicegebühr“, und das Versprechen,
 * dass der gezeigte Gesamtpreis der gezahlte ist. Wird in Warenkorb, Mini-Warenkorb und Kasse gleich gezeigt.
 */
defineProps<{
  pricing: { subtotal: number; deliveryFee: number; tip: number; total: number }
  /** Größere Gesamtsumme (Kasse). */
  large?: boolean
  totalTestId?: string
}>()
</script>

<template>
  <div>
    <dl class="space-y-1.5 text-sm">
      <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Zwischensumme') }}</dt><dd>{{ formatPrice(pricing.subtotal) }}</dd></div>
      <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Lieferkosten') }}</dt><dd>{{ pricing.deliveryFee === 0 ? $t('Gratis') : formatPrice(pricing.deliveryFee) }}</dd></div>
      <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Servicegebühr') }}</dt><dd>{{ $t('Keine') }}</dd></div>
      <div v-if="pricing.tip > 0" class="flex justify-between"><dt class="text-text-secondary">{{ $t('Trinkgeld') }}</dt><dd>{{ formatPrice(pricing.tip) }}</dd></div>
      <div class="flex items-baseline justify-between border-t border-divider pt-2 font-bold text-secondary" :class="large ? 'text-xl' : 'text-base'">
        <dt>{{ $t('Gesamt') }} <span class="text-xs font-normal text-text-secondary">{{ $t('inkl. MwSt.') }}</span></dt>
        <dd :data-testid="totalTestId">{{ formatPrice(pricing.total) }}</dd>
      </div>
    </dl>
    <p class="mt-2 text-xs text-text-secondary">{{ $t('Keine versteckten Kosten: Dieser Gesamtpreis ist der Betrag, den du zahlst.') }}</p>
  </div>
</template>
