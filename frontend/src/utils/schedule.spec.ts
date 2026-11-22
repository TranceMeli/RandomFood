import { describe, expect, it } from 'vitest'
import type { Restaurant } from '@/types'
import { dayOptions, parseHours, slotsFor, toIso } from './schedule'

const restaurant = {
  etaMin: 25,
  hours: [
    { days: 'Mo – Do', time: '11:00 – 22:00' },
    { days: 'Fr – Sa', time: '11:00 – 23:00' },
    { days: 'So', time: 'Ruhetag' },
  ],
} as Restaurant

// 18.11.2026 ist ein Mittwoch.
const wednesdayNoon = new Date(2026, 10, 18, 12, 0)

describe('Öffnungszeiten', () => {
  it('liest Zeiten je Wochentag und erkennt Ruhetage', () => {
    const hours = parseHours(restaurant.hours)
    expect(hours[0]).toEqual({ open: '11:00', close: '22:00' }) // Montag
    expect(hours[3]).toEqual({ open: '11:00', close: '22:00' }) // Donnerstag
    expect(hours[4]).toEqual({ open: '11:00', close: '23:00' }) // Freitag
    expect(hours[6]).toBeNull() // Sonntag: Ruhetag
  })

  it('bildet einzelne Tage ohne Bereich ab', () => {
    expect(parseHours([{ days: 'Mo', time: '10:00 – 12:00' }])[0]).toEqual({ open: '10:00', close: '12:00' })
  })
})

describe('Wunschzeiten', () => {
  it('beginnt heute nach dem Vorlauf im 15-Minuten-Raster und endet 15 Minuten vor Ladenschluss', () => {
    const slots = slotsFor(new Date(2026, 10, 18), restaurant, wednesdayNoon)
    expect(slots[0]).toBe('12:30') // 12:00 + 25 Minuten Vorlauf, aufgerundet
    expect(slots.at(-1)).toBe('21:45')
    expect(slots.every((s) => /^\d{2}:(00|15|30|45)$/.test(s))).toBe(true)
  })

  it('nutzt an späteren Tagen die volle Öffnungszeit', () => {
    const slots = slotsFor(new Date(2026, 10, 20), restaurant, wednesdayNoon) // Freitag
    expect([slots[0], slots.at(-1)]).toEqual(['11:00', '22:45'])
  })

  it('bietet an Ruhetagen und nach Ladenschluss nichts an', () => {
    expect(slotsFor(new Date(2026, 10, 22), restaurant, wednesdayNoon)).toEqual([]) // Sonntag
    expect(slotsFor(new Date(2026, 10, 18), restaurant, new Date(2026, 10, 18, 21, 30))).toEqual([])
  })

  it('bietet Tage ohne Slots nicht an und beschriftet Heute und Morgen', () => {
    const options = dayOptions(restaurant, wednesdayNoon)
    expect(options.slice(0, 2).map((o) => o.label)).toEqual(['Heute', 'Morgen'])
    expect(options.some((o) => o.date.getDay() === 0)).toBe(false) // kein Sonntag
    expect(options.length).toBe(6) // 7 Tage minus Sonntag
  })

  it('bietet spät am Abend nicht den schon vergangenen heutigen Tag an', () => {
    const options = dayOptions(restaurant, new Date(2026, 10, 18, 23, 40))
    expect(options[0]?.label).toBe('Morgen')
  })

  it('wandelt Datum und Uhrzeit in Ortszeit um', () => {
    expect(new Date(toIso('2026-11-19', '13:30')).getHours()).toBe(13)
    expect(new Date(toIso('2026-11-19', '13:30')).getMinutes()).toBe(30)
  })
})
