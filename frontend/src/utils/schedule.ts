import { intlLocale, t } from '@/i18n'
import type { OpeningHours, Restaurant } from '@/types'

const DAYS = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']

export interface DayHours {
  open: string
  close: string
}

/** Wandelt die Anzeige-Zeiten der API („Mo – Do“, „11:00 – 22:00“, „Ruhetag“) in Zeiten je Wochentag (0 = Montag). */
export function parseHours(hours: OpeningHours[]): (DayHours | null)[] {
  const result: (DayHours | null)[] = Array(7).fill(null)
  for (const entry of hours) {
    const [from, to = from] = entry.days.split(/\s*[–-]\s*/)
    const a = DAYS.indexOf(from ?? '')
    const b = DAYS.indexOf(to ?? '')
    const time = entry.time.match(/(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})/)
    if (a < 0 || b < 0 || !time) continue // „Ruhetag“ oder unbekanntes Format: bleibt null
    for (let d = a; d <= b; d++) result[d] = { open: time[1]!, close: time[2]! }
  }
  return result
}

const toMinutes = (hhmm: string): number => {
  const [h, m] = hhmm.split(':').map(Number) as [number, number]
  return h * 60 + m
}

const pad = (n: number) => String(n).padStart(2, '0')
export const formatSlot = (minutes: number): string => `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}`

/** Frühester Vorlauf in Minuten (entspricht der Regel im Backend: Lieferzeit, mindestens 20 Minuten). */
export const leadMinutes = (restaurant: Pick<Restaurant, 'etaMin'>): number => Math.max(restaurant.etaMin, 20)

/** Mögliche Wunschzeiten (HH:MM, 15-Minuten-Raster) an einem Tag. */
export function slotsFor(day: Date, restaurant: Restaurant, now: Date = new Date()): string[] {
  const hours = parseHours(restaurant.hours)[(day.getDay() + 6) % 7]
  if (!hours) return []
  const earliest = new Date(now.getTime() + leadMinutes(restaurant) * 60_000)
  const isSameDay = day.toDateString() === earliest.toDateString()
  const start = Math.max(toMinutes(hours.open), isSameDay ? Math.ceil((earliest.getHours() * 60 + earliest.getMinutes()) / 15) * 15 : 0)
  const end = toMinutes(hours.close) - 15 // spätestens 15 Minuten vor Ladenschluss
  const slots: string[] = []
  // Liegt „frühestens“ schon auf einem späteren Tag (z. B. kurz vor Mitternacht), gibt es heute keine Slots.
  if (day < new Date(earliest.getFullYear(), earliest.getMonth(), earliest.getDate())) return slots
  for (let m = start; m <= end; m += 15) slots.push(formatSlot(m))
  return slots
}

export interface DayOption {
  value: string // YYYY-MM-DD
  label: string
  date: Date
}

const iso = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

/** Wählbare Tage der nächsten 7 Tage, an denen es mindestens einen Slot gibt. */
export function dayOptions(restaurant: Restaurant, now: Date = new Date()): DayOption[] {
  const options: DayOption[] = []
  for (let i = 0; i < 7; i++) {
    const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() + i)
    if (!slotsFor(date, restaurant, now).length) continue
    const label =
      i === 0 ? t('Heute') : i === 1 ? t('Morgen') : date.toLocaleDateString(intlLocale.value, { weekday: 'short', day: '2-digit', month: '2-digit' })
    options.push({ value: iso(date), label, date })
  }
  return options
}

/** Datum (YYYY-MM-DD) und Uhrzeit (HH:MM) in Ortszeit als ISO-Zeitpunkt für die API. */
export function toIso(date: string, time: string): string {
  const [y, mo, d] = date.split('-').map(Number) as [number, number, number]
  const [h, mi] = time.split(':').map(Number) as [number, number]
  return new Date(y, mo - 1, d, h, mi).toISOString()
}
