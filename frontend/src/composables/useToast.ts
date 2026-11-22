import { ref } from 'vue'

export interface Toast {
  id: number
  message: string
}

const toasts = ref<Toast[]>([])
let nextId = 1

/** Globale, kurzlebige Rückmeldungen (z. B. „Zum Warenkorb hinzugefügt“). */
export function useToast() {
  function show(message: string, durationMs = 2800): void {
    const id = nextId++
    toasts.value.push({ id, message })
    setTimeout(() => {
      toasts.value = toasts.value.filter((t) => t.id !== id)
    }, durationMs)
  }
  return { toasts, show }
}
