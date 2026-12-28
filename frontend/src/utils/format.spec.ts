import { afterEach, describe, expect, it } from 'vitest'
import { setLocale } from '@/i18n'
import { formatPrice, round2 } from './format'

describe('Preisformat', () => {
  afterEach(() => setLocale('de'))

  it('formatiert Euro deutsch mit Komma', () => {
    setLocale('de')
    expect(formatPrice(12.9).replace(/\s/g, ' ')).toBe('12,90 €')
  })

  it('formatiert Euro englisch mit Punkt und Symbol vorn', () => {
    setLocale('en')
    expect(formatPrice(12.9)).toBe('€12.90')
  })

  it('zeigt Tausender und Null korrekt', () => {
    setLocale('en')
    expect(formatPrice(0)).toBe('€0.00')
    expect(formatPrice(1234.5)).toBe('€1,234.50')
  })
})

describe('round2', () => {
  it('rundet Fließkomma-Rauschen auf Cent', () => {
    expect(round2(0.1 + 0.2)).toBe(0.3)
    expect(round2(10.9 * 3)).toBe(32.7)
  })

  it('rundet kaufmännisch bei halben Cent', () => {
    expect(round2(1.005)).toBe(1.01)
    expect(round2(2.675)).toBe(2.68)
  })
})
