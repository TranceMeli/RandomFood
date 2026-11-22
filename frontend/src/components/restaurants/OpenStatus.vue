<script setup lang="ts">
import { CircleCheck, Clock } from '@lucide/vue'
import { translateServerMessage } from '@/i18n/serverMessages'
import type { OpeningStatus } from '@/types'

/** Öffnungsstatus als Text mit Symbol (nie nur Farbe). Ohne hinterlegte Zeiten (`isOpen` = null) bleibt er leer. */
defineProps<{ status: OpeningStatus }>()
</script>

<template>
  <span v-if="status.isOpen === true" class="inline-flex items-center gap-1 font-semibold text-success" data-testid="open-status">
    <CircleCheck class="size-4" aria-hidden="true" /> {{ status.openUntil ? $t('Geöffnet bis {time}', { time: status.openUntil }) : $t('Geöffnet') }}
  </span>
  <span v-else-if="status.isOpen === false" class="inline-flex items-center gap-1 font-semibold text-warning" data-testid="open-status">
    <Clock class="size-4" aria-hidden="true" /> {{ $t('Geschlossen') }}{{ status.nextOpen ? ` · ${translateServerMessage(status.nextOpen)}` : '' }}
  </span>
</template>
