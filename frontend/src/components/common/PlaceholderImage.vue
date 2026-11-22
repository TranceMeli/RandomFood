<script setup lang="ts">
import { computed } from 'vue'

/** Demo-Platzhalter statt Food-Fotografie: Farbverlauf nach Farbton plus Emoji. */
const props = withDefaults(defineProps<{ hue: number; emoji: string; size?: 'sm' | 'md' | 'lg' }>(), { size: 'md' })

const style = computed(() => ({
  background: `linear-gradient(135deg, hsl(${props.hue} 90% 90%), hsl(${props.hue} 80% 74%))`,
}))
const emojiSize = computed(() => ({ sm: 'text-3xl', md: 'text-5xl', lg: 'text-7xl' })[props.size])
</script>

<template>
  <div class="grid size-full place-items-center overflow-hidden" :style="style" role="img" :aria-label="$t('Demo-Bild')">
    <span :class="emojiSize" aria-hidden="true">{{ emoji }}</span>
  </div>
</template>
