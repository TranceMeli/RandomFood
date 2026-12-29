import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { restaurants } from '@/data/mock'
import { i18nPlugin } from '@/i18n'
import RestaurantMap from './RestaurantMap.vue'

const mountIt = async (list = restaurants) => {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/:p(.*)*', component: { template: '<div />' } }] })
  await router.push('/')
  return mount(RestaurantMap, { props: { restaurants: list }, global: { plugins: [i18nPlugin, router] } })
}

describe('RestaurantMap', () => {
  it('zeigt für jedes Restaurant mit Standort einen Pin, der zum Restaurant verlinkt', async () => {
    const pins = (await mountIt()).findAll('[data-testid=map-pin]')
    expect(pins).toHaveLength(restaurants.length)
    expect(pins[0]!.attributes('href')).toBe(`/restaurants/${restaurants[0]!.id}`)
  })

  it('beschriftet jeden Pin mit Name und Öffnungsstatus für Screenreader', async () => {
    const pin = (await mountIt()).get('[data-testid=map-pin]')
    expect(pin.attributes('aria-label')).toMatch(/^Bella Italia, (geöffnet|geschlossen)$/)
  })

  it('lässt Restaurants ohne Standort aus und sagt das', async () => {
    const list = restaurants.map((r, i) => (i === 0 ? { ...r, latitude: null, longitude: null } : r))
    const wrapper = await mountIt(list)
    expect(wrapper.findAll('[data-testid=map-pin]')).toHaveLength(restaurants.length - 1)
    expect(wrapper.text()).toContain('1 Restaurant ohne Standort steht nur in der Liste.')
  })

  it('erklärt, dass die Karte schematisch ist', async () => {
    expect((await mountIt()).text()).toContain('Schematische Karte')
  })
})
