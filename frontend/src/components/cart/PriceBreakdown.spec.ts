import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { i18nPlugin } from '@/i18n'
import PriceBreakdown from './PriceBreakdown.vue'

const mountIt = (pricing: { subtotal: number; deliveryFee: number; tip: number; total: number }) =>
  mount(PriceBreakdown, { props: { pricing, totalTestId: 'total' }, global: { plugins: [i18nPlugin] } })

describe('PriceBreakdown', () => {
  it('zeigt jede Position einzeln, auch „keine Servicegebühr“', () => {
    const text = mountIt({ subtotal: 23.3, deliveryFee: 2.49, tip: 0, total: 25.79 }).text()
    expect(text).toContain('Zwischensumme')
    expect(text).toContain('Lieferkosten')
    expect(text).toMatch(/Servicegebühr\s*Keine/)
    expect(text).toContain('inkl. MwSt.')
    expect(text).toContain('Keine versteckten Kosten')
  })

  it('zeigt das Trinkgeld nur, wenn eines gewählt ist', () => {
    expect(mountIt({ subtotal: 20, deliveryFee: 0, tip: 0, total: 20 }).text()).not.toContain('Trinkgeld')
    expect(mountIt({ subtotal: 20, deliveryFee: 0, tip: 2, total: 22 }).text()).toContain('Trinkgeld')
  })

  it('nennt kostenlose Lieferung „Gratis“ und trägt die Test-ID an der Gesamtsumme', () => {
    const wrapper = mountIt({ subtotal: 20, deliveryFee: 0, tip: 0, total: 20 })
    expect(wrapper.text()).toContain('Gratis')
    expect(wrapper.get('[data-testid=total]').text()).toContain('20,00')
  })
})
