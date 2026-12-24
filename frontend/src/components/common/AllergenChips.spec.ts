import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { i18nPlugin } from '@/i18n'
import AllergenChips from './AllergenChips.vue'

const mountIt = (dish: { allergens: ('gluten' | 'milk')[]; allergenInfoComplete: boolean }) =>
  mount(AllergenChips, { props: { dish }, global: { plugins: [i18nPlugin] } })

describe('AllergenChips', () => {
  it('listet Allergene mit Namen', () => {
    const text = mountIt({ allergens: ['gluten', 'milk'], allergenInfoComplete: true }).text()
    expect(text).toContain('Gluten')
    expect(text).toContain('Milch')
  })

  it('kennzeichnet unvollständige Angaben, statt „keine Allergene“ zu behaupten', () => {
    const text = mountIt({ allergens: [], allergenInfoComplete: false }).text()
    expect(text).toContain('Allergene ungeprüft')
  })

  it('zeigt bei geprüften Gerichten ohne Allergene nichts an', () => {
    expect(mountIt({ allergens: [], allergenInfoComplete: true }).findAll('li')).toHaveLength(0)
  })
})
