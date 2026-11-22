import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { beforeEach, describe, expect, it } from 'vitest'
import {
  ALLERGEN_LABELS,
  COURSE_LABELS,
  DIET_FILTER_LABELS,
  DIET_LABELS,
  ORDER_STATUS_LABELS,
  PAYMENT_LABELS,
  ROLE_LABELS,
  STATUS_ACTION_LABELS,
  WEEKDAY_LABELS,
} from '@/utils/labels'
import { catalogEn } from './catalogEn'
import { en } from './en'
import { locale, setLocale, t, tc } from './index'
import { translateServerMessage } from './serverMessages'

const SRC = join(process.cwd(), 'src')

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) return name === 'i18n' ? [] : sourceFiles(path)
    return /\.(vue|ts)$/.test(name) && !name.includes('.spec.') ? [path] : []
  })
}

const USAGE = /(?<![\w])\$?t\(\s*(?:'((?:\\.|[^'\\])*)'|"((?:\\.|[^"\\])*)")/g
const LABEL = /\blabel:\s*'((?:\\.|[^'\\])*)'/g
const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()

describe('Übersetzungen', () => {
  beforeEach(() => setLocale('de'))

  it('jeder im Code benutzte Text hat eine englische Übersetzung', () => {
    const missing: string[] = []
    for (const file of sourceFiles(SRC)) {
      for (const match of readFileSync(file, 'utf-8').matchAll(USAGE)) {
        const key = (match[1] ?? match[2] ?? '').replace(/\\(['"\\])/g, '$1')
        if (!(key in en)) missing.push(`${file.slice(SRC.length + 1)}: ${key}`)
      }
      // Feste Listen (Tabs, Schritte …) tragen den deutschen Text im Feld `label`; die Ansicht übersetzt ihn.
      for (const match of readFileSync(file, 'utf-8').matchAll(LABEL)) {
        const label = match[1] ?? ''
        if (/[a-zäöü]/.test(label) && !(label in en)) missing.push(`${file.slice(SRC.length + 1)}: ${label}`)
      }
    }
    expect(missing).toEqual([])
  })

  it('feste Beschriftungen (Gänge, Status, Rollen …) sind übersetzt', () => {
    const labels = [
      ...Object.values(COURSE_LABELS),
      ...Object.values(ALLERGEN_LABELS),
      ...Object.values(DIET_LABELS),
      ...Object.values(DIET_FILTER_LABELS),
      ...Object.values(ORDER_STATUS_LABELS),
      ...Object.values(PAYMENT_LABELS),
      ...Object.values(ROLE_LABELS),
      ...Object.values(STATUS_ACTION_LABELS),
      ...WEEKDAY_LABELS,
    ]
    expect(labels.filter((label) => !(label in en))).toEqual([])
  })

  it('Übersetzungen behalten die Platzhalter des Originals', () => {
    const broken = Object.entries(en).filter(([key, value]) => placeholders(key).join() !== placeholders(value).join())
    expect(broken.map(([key]) => key)).toEqual([])
  })

  it('setzt Platzhalter ein und fällt ohne Übersetzung auf Deutsch zurück', () => {
    expect(t('Warenkorb · {n} Artikel', { n: 3 })).toBe('Warenkorb · 3 Artikel')
    setLocale('en')
    expect(t('Warenkorb · {n} Artikel', { n: 3 })).toBe('Cart · 3 items')
    expect(t('Gibt es nicht im Wörterbuch')).toBe('Gibt es nicht im Wörterbuch')
    expect(locale.value).toBe('en')
  })

  it('übersetzt Servermeldungen mit Zahlen und Namen', () => {
    setLocale('en')
    expect(translateServerMessage('Der Mindestbestellwert von 15.00 € ist nicht erreicht (es fehlen 4,50 €).')).toBe(
      'The minimum order value of €15.00 has not been reached (€4.50 missing).',
    )
    expect(translateServerMessage('Nicht mehr verfügbar: Pizza, Salat.')).toBe('No longer available: Pizza, Salat.')
    expect(translateServerMessage('Morgen ab 11:00')).toBe('Tomorrow from 11:00')
    expect(translateServerMessage('Erhöhe das Budget auf mindestens 25 €.')).toBe('Raise the budget to at least €25.')
    setLocale('de')
    expect(translateServerMessage('Morgen ab 11:00')).toBe('Morgen ab 11:00')
  })

  it('Beispieldaten (Beschreibungen, deutsche Gerichtnamen, Optionen) sind übersetzt', () => {
    const fixture = JSON.parse(readFileSync(join(process.cwd(), '../backend/catalog/fixtures/demo_catalog.json'), 'utf-8')) as {
      restaurants: { description: string }[]
      dishes: { name: string; description: string; optionGroups: { name: string; options: { name: string }[] }[] }[]
    }
    const missing: string[] = []
    const check = (text: string) => {
      if (!(text in catalogEn) && !(text in en)) missing.push(text)
    }
    fixture.restaurants.forEach((r) => check(r.description))
    for (const dish of fixture.dishes) {
      check(dish.description)
      dish.optionGroups.forEach((g) => {
        check(g.name)
        g.options.forEach((o) => check(o.name))
      })
    }
    expect(missing).toEqual([])
  })

  it('übersetzt Beispieldaten nur auf Englisch und ohne Warnung für Eigennamen', () => {
    expect(tc('Linsensuppe')).toBe('Linsensuppe')
    setLocale('en')
    expect(tc('Linsensuppe')).toBe('Lentil soup')
    expect(tc('Pizza Margherita')).toBe('Pizza Margherita')
    expect(tc(undefined)).toBe('')
  })
})
