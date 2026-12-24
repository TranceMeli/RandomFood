import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { i18nPlugin } from '@/i18n'
import MinOrderProgress from './MinOrderProgress.vue'

const mountIt = (props: { minOrder: number; subtotal: number; missing: number }) =>
  mount(MinOrderProgress, { props, global: { plugins: [i18nPlugin] } })

describe('MinOrderProgress', () => {
  it('zeigt den fehlenden Betrag und den Fortschritt', () => {
    const wrapper = mountIt({ minOrder: 15, subtotal: 10.9, missing: 4.1 })
    expect(wrapper.text()).toContain('Mindestbestellwert')
    expect(wrapper.get('[role=progressbar]').attributes('aria-valuenow')).toBe('73')
  })

  it('verschwindet, sobald der Mindestbestellwert erreicht ist', () => {
    const wrapper = mountIt({ minOrder: 15, subtotal: 20, missing: 0 })
    expect(wrapper.find('[role=progressbar]').exists()).toBe(false)
  })
})
