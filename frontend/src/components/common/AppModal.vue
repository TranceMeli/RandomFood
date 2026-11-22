<script setup lang="ts">
import { X } from '@lucide/vue'
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

defineProps<{ title: string }>()
const emit = defineEmits<{ close: [] }>()

const dialog = ref<HTMLElement | null>(null)
let previouslyFocused: HTMLElement | null = null

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    emit('close')
    return
  }
  if (e.key !== 'Tab' || !dialog.value) return
  // Fokus im Dialog halten (Tab-Falle), damit Tastaturnutzer nicht hinter den Dialog geraten.
  const items = [...dialog.value.querySelectorAll<HTMLElement>(FOCUSABLE)]
  if (!items.length) return
  const first = items[0]!
  const last = items[items.length - 1]!
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault()
    last.focus()
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault()
    first.focus()
  }
}

onMounted(async () => {
  previouslyFocused = document.activeElement as HTMLElement | null
  document.addEventListener('keydown', onKey)
  await nextTick()
  // Bevorzugt das markierte Feld, sonst das erste Formularfeld, sonst der Dialog selbst.
  const target =
    dialog.value?.querySelector<HTMLElement>('[data-autofocus]') ??
    dialog.value?.querySelector<HTMLElement>('input:not([type=checkbox]), select, textarea') ??
    dialog.value
  target?.focus()
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKey)
  previouslyFocused?.focus?.() // Fokus dorthin zurück, wo der Nutzer war
})
</script>

<template>
  <Teleport to="body">
    <div
      class="fixed inset-0 z-40 flex items-end justify-center bg-dark/50 p-0 sm:items-center sm:p-4"
      @click.self="emit('close')"
    >
      <div
        ref="dialog"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        tabindex="-1"
        class="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-3xl bg-surface shadow-xl outline-none sm:rounded-3xl"
      >
        <div class="sticky top-0 z-10 flex justify-end p-3">
          <button
            type="button"
            class="grid size-11 place-items-center rounded-full bg-surface/90 text-text-secondary shadow-card hover:bg-surface-2"
            :aria-label="$t('Schließen')"
            @click="emit('close')"
          >
            <X class="size-5" aria-hidden="true" />
          </button>
        </div>
        <div class="-mt-14">
          <slot />
        </div>
      </div>
    </div>
  </Teleport>
</template>
