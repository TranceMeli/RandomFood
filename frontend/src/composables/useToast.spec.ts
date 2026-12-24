import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useToast } from './useToast'

describe('useToast', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => {
    const { toasts, dismiss } = useToast()
    toasts.value.map((t) => t.id).forEach(dismiss)
    vi.useRealTimers()
  })

  it('blendet Meldungen nach der Dauer aus', () => {
    const { toasts, show } = useToast()
    show('Hallo', 1000)
    expect(toasts.value).toHaveLength(1)
    vi.advanceTimersByTime(1001)
    expect(toasts.value).toHaveLength(0)
  })

  it('fasst gleichartige Meldungen zu einer zusammen und verlängert sie', () => {
    const { toasts, showGrouped } = useToast()
    const message = (n: number) => (n === 1 ? 'Eins' : `${n} Artikel`)
    showGrouped('cart', message, 2000)
    vi.advanceTimersByTime(1500)
    showGrouped('cart', message, 2000)
    showGrouped('cart', message, 2000)
    expect(toasts.value).toHaveLength(1)
    expect(toasts.value[0]?.message).toBe('3 Artikel')
    vi.advanceTimersByTime(1500) // wäre ohne Verlängerung schon weg
    expect(toasts.value).toHaveLength(1)
    vi.advanceTimersByTime(600)
    expect(toasts.value).toHaveLength(0)
  })

  it('startet nach dem Ausblenden eine neue Gruppe und führt die Rückgängig-Aktion aus', () => {
    const { toasts, showGrouped } = useToast()
    const undo = vi.fn()
    showGrouped('cart', (n) => `n=${n}`, 1000, { label: 'Rückgängig', run: undo })
    vi.advanceTimersByTime(1001)
    showGrouped('cart', (n) => `n=${n}`, 1000)
    expect(toasts.value[0]?.message).toBe('n=1')
    expect(undo).not.toHaveBeenCalled()
  })
})
