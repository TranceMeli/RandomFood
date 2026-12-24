<script setup lang="ts">
import { Ellipsis } from '@lucide/vue'
import { nextTick, onBeforeUnmount, ref } from 'vue'

/** Menü hinter „…“ für seltene Aktionen. Einträge sind `<button role="menuitem">` im Slot. */
defineProps<{ label: string }>()

const open = ref(false)
const root = ref<HTMLElement | null>(null)

function onDocumentClick(e: MouseEvent) {
  if (root.value && !root.value.contains(e.target as Node)) close()
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    close()
    root.value?.querySelector<HTMLElement>('button[aria-haspopup]')?.focus()
  }
}

async function toggle() {
  open.value = !open.value
  if (!open.value) return
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKey)
  await nextTick()
  root.value?.querySelector<HTMLElement>('[role=menuitem]')?.focus()
}

function close() {
  open.value = false
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKey)
}

onBeforeUnmount(close)
</script>

<template>
  <div ref="root" class="relative">
    <button
      type="button"
      class="grid size-9 place-items-center rounded-full text-text-secondary transition-colors hover:bg-surface-2 hover:text-cta"
      aria-haspopup="menu"
      :aria-expanded="open"
      :aria-label="label"
      @click="toggle"
    >
      <Ellipsis class="size-5" aria-hidden="true" />
    </button>
    <div
      v-if="open"
      role="menu"
      class="absolute right-0 top-full z-20 mt-1 min-w-52 rounded-xl border border-border bg-surface p-1 shadow-card"
      @click="close"
    >
      <slot />
    </div>
  </div>
</template>
