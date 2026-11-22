<script setup lang="ts">
import { t } from '@/i18n'
import { getRestaurant } from '@/data/catalog'
import { useToast } from '@/composables/useToast'
import { useCartStore } from '@/stores/cart'
import AppButton from '@/components/common/AppButton.vue'
import AppModal from '@/components/common/AppModal.vue'

const cart = useCartStore()
const { show } = useToast()

function decide(replace: boolean) {
  const name = cart.conflict?.name
  cart.resolveConflict(replace)
  if (replace && name) show(t('{name} zum neuen Warenkorb hinzugefügt', { name }))
}
</script>

<template>
  <AppModal v-if="cart.conflict" :title="$t('Warenkorb enthält anderes Restaurant')" @close="decide(false)">
    <div class="px-6 pb-6 pt-14">
      <h2 class="text-xl font-bold text-secondary">{{ $t('Neuen Warenkorb beginnen?') }}</h2>
      <p class="mt-2 text-sm text-text-secondary">
        {{
          $t('Dein Warenkorb enthält Artikel von {current}. Eine Bestellung kann nur Artikel eines Restaurants enthalten. {dish} ist von {other}.', {
            current: cart.restaurant?.name ?? '',
            dish: cart.conflict.name,
            other: getRestaurant(cart.conflict.restaurantId)?.name ?? '',
          })
        }}
      </p>
      <div class="mt-6 flex flex-col gap-2 sm:flex-row-reverse">
        <AppButton @click="decide(true)">{{ $t('Warenkorb leeren und hinzufügen') }}</AppButton>
        <AppButton variant="outline" @click="decide(false)">{{ $t('Abbrechen') }}</AppButton>
      </div>
    </div>
  </AppModal>
</template>
