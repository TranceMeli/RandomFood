import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/services/menuGeneratorApi'
import type { GeneratedMenu } from '@/utils/menuGenerator'
import { useMenuGeneratorStore } from './menuGenerator'

vi.mock('@/services/menuGeneratorApi')

const menu = (id: string): GeneratedMenu =>
  ({ restaurantId: 'bella-italia', slots: [{ course: 'main', locked: false, dish: { id, name: `Gericht ${id}`, price: 10 } }] }) as unknown as GeneratedMenu

describe('Menügenerator-Store: Rückgängig', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.mocked(api.generate).mockReset()
  })

  it('stellt nach „Neu generieren“ das vorherige Menü wieder her', async () => {
    vi.mocked(api.generate)
      .mockResolvedValueOnce({ menu: menu('1'), issues: [] })
      .mockResolvedValueOnce({ menu: menu('2'), issues: [] })
    const store = useMenuGeneratorStore()
    await store.generate()
    expect(store.previous).toBeNull()
    await store.regenerate()
    expect(store.menu?.slots[0]?.dish.id).toBe('2')
    expect(store.previous?.menu.slots[0]?.dish.id).toBe('1')

    store.undo()
    expect(store.menu?.slots[0]?.dish.id).toBe('1')
    expect(store.previous).toBeNull()
  })

  it('merkt sich auch das Menü vor einem komplett neuen Generieren', async () => {
    vi.mocked(api.generate)
      .mockResolvedValueOnce({ menu: menu('1'), issues: [] })
      .mockResolvedValueOnce({ menu: menu('3'), issues: [] })
    const store = useMenuGeneratorStore()
    await store.generate()
    await store.generate()
    expect(store.menu?.slots[0]?.dish.id).toBe('3')
    store.undo()
    expect(store.menu?.slots[0]?.dish.id).toBe('1')
  })
})
