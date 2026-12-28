<script setup lang="ts">
import { locale, setLocale, type Locale } from '@/i18n'

const options: { value: Locale; label: string; name: string }[] = [
  { value: 'de', label: 'DE', name: 'Deutsch' },
  { value: 'en', label: 'EN', name: 'English' },
]
</script>

<template>
  <div class="inline-flex rounded-full border border-border-strong p-0.5" role="group" :aria-label="$t('Sprache')">
    <button
      v-for="o in options"
      :key="o.value"
      type="button"
      lang="en"
      class="min-h-9 min-w-10 rounded-full px-2.5 text-sm font-semibold transition-colors"
      :class="locale === o.value ? 'bg-cta text-white' : 'text-text-secondary hover:bg-surface-2'"
      :aria-pressed="locale === o.value"
      :aria-label="`${o.label}, ${o.name}`"
      @click="setLocale(o.value)"
    >
      {{ o.label }}
    </button>
  </div>
</template>
