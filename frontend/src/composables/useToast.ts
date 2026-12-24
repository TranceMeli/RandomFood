import { ref } from 'vue'

export interface ToastAction {
  label: string
  run: () => void
}

export interface Toast {
  id: number
  message: string
  action?: ToastAction
}

const toasts = ref<Toast[]>([])
let nextId = 1
const timers = new Map<number, ReturnType<typeof setTimeout>>()
const groups = new Map<string, { id: number; count: number }>()

function dismiss(id: number): void {
  clearTimeout(timers.get(id))
  timers.delete(id)
  toasts.value = toasts.value.filter((t) => t.id !== id)
}

function schedule(id: number, durationMs: number): void {
  clearTimeout(timers.get(id))
  timers.set(id, setTimeout(() => dismiss(id), durationMs))
}

/** Globale, kurzlebige Rückmeldungen (z. B. „Zum Warenkorb hinzugefügt“). */
export function useToast() {
  function show(message: string, durationMs = 2800, action?: ToastAction): void {
    const id = nextId++
    toasts.value.push({ id, message, action })
    schedule(id, durationMs)
  }

  /**
   * Fasst gleichartige Meldungen zusammen: Solange die erste noch sichtbar ist, wird ihr Text mit der
   * wachsenden Anzahl ersetzt, statt weitere Hinweise zu stapeln, die Inhalte überdecken.
   */
  function showGrouped(key: string, message: (count: number) => string, durationMs = 4000, action?: ToastAction): void {
    const group = groups.get(key)
    const existing = group && toasts.value.find((t) => t.id === group.id)
    if (group && existing) {
      group.count++
      existing.message = message(group.count)
      existing.action = action
      schedule(group.id, durationMs)
      return
    }
    const id = nextId++
    groups.set(key, { id, count: 1 })
    toasts.value.push({ id, message: message(1), action })
    schedule(id, durationMs)
  }

  return { toasts, show, showGrouped, dismiss }
}
