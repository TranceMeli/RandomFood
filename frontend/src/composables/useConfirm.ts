import { ref } from 'vue'

export interface ConfirmOptions {
  title: string
  message: string
  confirmLabel: string
  /** Rot hervorgehobene Bestätigung für zerstörerische Aktionen. */
  danger?: boolean
  cancelLabel?: string
}

interface Pending extends ConfirmOptions {
  resolve: (confirmed: boolean) => void
}

const pending = ref<Pending | null>(null)

/** Eigener Bestätigungsdialog statt `window.confirm` (einheitliches Aussehen, Tastatur- und Screenreader-tauglich). */
export function useConfirm() {
  function confirm(options: ConfirmOptions): Promise<boolean> {
    // Eine zweite Anfrage verwirft die erste, damit nie zwei Dialoge gleichzeitig offen sind.
    pending.value?.resolve(false)
    return new Promise((resolve) => {
      pending.value = { ...options, resolve }
    })
  }

  function answer(confirmed: boolean): void {
    pending.value?.resolve(confirmed)
    pending.value = null
  }

  return { pending, confirm, answer }
}
