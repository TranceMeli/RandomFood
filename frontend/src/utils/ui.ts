/** Gemeinsame Tailwind-Klassen für Formularfelder und Chips. */
export const inputClass =
  'w-full rounded-xl border border-border-strong bg-background px-3.5 py-2.5 text-sm outline-none focus:border-primary'

export const chipClass = (active: boolean): string[] => [
  'rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors',
  active ? 'border-cta bg-cta text-white' : 'border-border bg-surface text-text-secondary hover:bg-surface-2',
]
