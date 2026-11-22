<script setup lang="ts">
// `page`: Die Meldung ersetzt den ganzen Seiteninhalt und ist dann die Hauptüberschrift (h1).
defineProps<{ title: string; text?: string; page?: boolean }>()
</script>

<template>
  <div class="rounded-2xl border border-dashed border-border bg-surface px-6 py-12 text-center">
    <component :is="page ? 'h1' : 'h2'" class="text-lg font-bold text-secondary">{{ title }}</component>
    <p v-if="text" class="mx-auto mt-1 max-w-md text-sm text-text-secondary">{{ text }}</p>
    <div class="mt-5 flex justify-center"><slot /></div>
  </div>
</template>
