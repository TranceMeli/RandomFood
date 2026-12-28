import { beforeEach, describe, expect, it } from 'vitest'
import { seedBrowserState } from './browserState'
import { guestOrders } from './guestOrders'

describe('Gast-Bestellungen in der Session', () => {
  beforeEach(() => seedBrowserState({}))

  it('merkt sich Schlüssel je Bestellung und liefert die zuletzt gemerkte', () => {
    guestOrders.remember('RF-AAAA1111', 'tok-a')
    guestOrders.remember('RF-BBBB2222', 'tok-b')
    expect(guestOrders.tokenFor('RF-AAAA1111')).toBe('tok-a')
    expect(guestOrders.latest()).toEqual({ reference: 'RF-BBBB2222', token: 'tok-b' })
    guestOrders.remember('RF-AAAA1111', 'tok-a') // erneut gemerkt = wieder die neueste
    expect(guestOrders.latest()?.reference).toBe('RF-AAAA1111')
  })

  it('vergisst Bestellungen und behält höchstens zehn', () => {
    for (let i = 0; i < 12; i++) guestOrders.remember(`RF-${i}`, `t${i}`)
    expect(guestOrders.tokenFor('RF-0')).toBeNull()
    expect(guestOrders.tokenFor('RF-11')).toBe('t11')
    guestOrders.forget('RF-11')
    expect(guestOrders.tokenFor('RF-11')).toBeNull()
  })

  it('übersteht kaputte Daten im Zustand', () => {
    seedBrowserState({ guestOrders: [1, 2] as never })
    expect(guestOrders.tokenFor('x')).toBeNull()
  })
})
