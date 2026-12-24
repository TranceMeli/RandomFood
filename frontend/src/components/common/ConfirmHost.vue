<script setup lang="ts">
import { useConfirm } from '@/composables/useConfirm'
import AppButton from './AppButton.vue'
import AppModal from './AppModal.vue'

const { pending, answer } = useConfirm()
</script>

<template>
  <AppModal v-if="pending" :title="pending.title" @close="answer(false)">
    <div class="px-6 pb-6 pt-14">
      <h2 class="text-xl font-bold text-secondary">{{ pending.title }}</h2>
      <p class="mt-2 text-base text-text-secondary">{{ pending.message }}</p>
      <div class="mt-6 flex flex-col gap-2 sm:flex-row-reverse">
        <button
          type="button"
          :data-autofocus="pending.danger ? undefined : ''"
          class="inline-flex items-center justify-center rounded-full px-5 py-3 text-sm font-semibold text-white transition-colors"
          :class="pending.danger ? 'bg-danger hover:bg-danger-hover' : 'bg-cta hover:bg-cta-hover'"
          @click="answer(true)"
        >
          {{ pending.confirmLabel }}
        </button>
        <!-- Bei zerstörerischen Aktionen startet der Fokus auf „Abbrechen“, damit ein versehentliches Enter nichts löscht. -->
        <AppButton variant="outline" :data-autofocus="pending.danger ? '' : undefined" @click="answer(false)">{{ pending.cancelLabel ?? $t('Abbrechen') }}</AppButton>
      </div>
    </div>
  </AppModal>
</template>
