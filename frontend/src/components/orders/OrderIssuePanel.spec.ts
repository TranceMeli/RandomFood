import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { i18nPlugin } from '@/i18n'
import * as ordersApi from '@/services/ordersApi'
import type { Order, OrderIssue } from '@/types'
import OrderIssuePanel from './OrderIssuePanel.vue'

vi.mock('@/services/ordersApi')

const issue: OrderIssue = {
  reason: 'missing_item', items: [1], message: 'fehlt', status: 'open', refundAmount: 0, suggestedRefund: 12.4,
  resolutionNote: '', createdAt: '2026-11-18T12:00:00Z', resolvedAt: null,
}

const order = (extra: Partial<Order> = {}): Order =>
  ({
    id: 'RF-1', total: 30, canReportIssue: false, canResolveIssue: false, issue: null,
    items: [{ id: 1, name: 'Pizza Margherita', quantity: 1, lineTotal: 12.4 }, { id: 2, name: 'Tiramisu', quantity: 1, lineTotal: 5.5 }],
    ...extra,
  }) as unknown as Order

const mountIt = (o: Order) => mount(OrderIssuePanel, { props: { order: o }, global: { plugins: [i18nPlugin] } })

describe('OrderIssuePanel', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('bleibt unsichtbar, wenn nichts gemeldet werden kann und nichts gemeldet ist', () => {
    expect(mountIt(order()).find('[data-testid=issue-panel]').exists()).toBe(false)
  })

  it('verlangt mindestens einen Artikel, wenn einer fehlt, und sendet erst dann', async () => {
    const wrapper = mountIt(order({ canReportIssue: true }))
    await wrapper.find('button').trigger('click') // „Problem melden“
    await wrapper.find('form').trigger('submit')
    expect(wrapper.text()).toContain('Bitte wähle mindestens einen Artikel.')
    expect(ordersApi.reportIssue).not.toHaveBeenCalled()

    vi.mocked(ordersApi.reportIssue).mockResolvedValue(order({ issue }))
    await wrapper.findAll('input[type=checkbox]')[1]!.setValue(true)
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(ordersApi.reportIssue).toHaveBeenCalledWith('RF-1', { reason: 'missing_item', items: [2], message: '' }, null)
    expect(wrapper.emitted('updated')).toHaveLength(1)
  })

  it('fragt bei „Zu spät“ nicht nach Artikeln', async () => {
    vi.mocked(ordersApi.reportIssue).mockResolvedValue(order({ issue }))
    const wrapper = mountIt(order({ canReportIssue: true }))
    await wrapper.find('button').trigger('click')
    await wrapper.find('input[value=late]').setValue(true)
    expect(wrapper.find('input[type=checkbox]').exists()).toBe(false)
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(ordersApi.reportIssue).toHaveBeenCalledWith('RF-1', { reason: 'late', items: [], message: '' }, null)
  })

  it('zeigt dem Kunden den Stand der Meldung, aber keine Entscheidung', () => {
    const wrapper = mountIt(order({ issue }))
    expect(wrapper.get('[data-testid=issue-status]').text()).toBe('In Prüfung')
    expect(wrapper.text()).toContain('1× Pizza Margherita')
    expect(wrapper.text()).not.toContain('Erstatten')
  })

  it('zeigt eine bereits gebuchte Erstattung mit Betrag und Antwort', () => {
    const wrapper = mountIt(order({ issue: { ...issue, status: 'approved', refundAmount: 12.4, resolutionNote: 'Tut uns leid' } }))
    expect(wrapper.get('[data-testid=issue-refund]').text()).toContain('12,40')
    expect(wrapper.text()).toContain('Tut uns leid')
  })

  it('lässt das Restaurant erstatten (Vorschlag) und verhindert zu hohe Beträge und leere Ablehnungen', async () => {
    vi.mocked(ordersApi.resolveIssue).mockResolvedValue(order({ issue: { ...issue, status: 'approved' } }))
    const wrapper = mountIt(order({ issue, canResolveIssue: true }))
    const [approve, reject] = wrapper.findAll('form button')

    await reject!.trigger('click')
    expect(wrapper.text()).toContain('Bitte nenne dem Kunden einen Grund für die Ablehnung.')
    await wrapper.find('input[inputmode=decimal]').setValue('99')
    await approve!.trigger('click')
    expect(wrapper.text()).toContain('darf den Bestellwert nicht übersteigen')
    expect(ordersApi.resolveIssue).not.toHaveBeenCalled()

    await wrapper.find('input[inputmode=decimal]').setValue('')
    await approve!.trigger('click')
    await flushPromises()
    expect(ordersApi.resolveIssue).toHaveBeenCalledWith('RF-1', { decision: 'approve', refundAmount: 12.4, note: '' })
  })
})
