/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

/**
 * Schützt die Farbpalette vor Rückschritten: liest die Tokens direkt aus style.css und prüft
 * die WCAG-2.2-Kontraste (Text 4,5 : 1, große Texte und Bedienelemente 3 : 1).
 */
const css = readFileSync('src/style.css', 'utf8') // Vitest läuft im Ordner frontend/
const token = (name: string): string => {
  const match = css.match(new RegExp(String.raw`--color-${name}:\s*(#[0-9a-fA-F]{6})`))
  if (!match) throw new Error(`Token --color-${name} nicht gefunden`)
  return match[1]!
}

const channel = (v: number) => {
  const c = v / 255
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
}
const luminance = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number]
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
}
const contrast = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number]
  return (hi + 0.05) / (lo + 0.05)
}
/** Mischt `fg` mit `alpha` über `bg` (Tailwind: bg-danger/10). */
const tint = (fg: string, bg: string, alpha: number) => {
  const mix = (i: number) => Math.round(parseInt(fg.slice(i, i + 2), 16) * alpha + parseInt(bg.slice(i, i + 2), 16) * (1 - alpha))
  return `#${[1, 3, 5].map((i) => mix(i).toString(16).padStart(2, '0')).join('')}`
}

const surfaces = ['background', 'surface', 'surface-2', 'primary-light'].map((n) => [n, token(n)] as const)

describe('Kontraste der Farbpalette (WCAG 2.2 AA)', () => {
  it.each(['text-primary', 'text-secondary', 'text-muted', 'cta', 'success', 'warning', 'danger', 'info', 'secondary'])(
    'Text %s erreicht 4,5 : 1 auf allen Flächen',
    (name) => {
      for (const [surface, hex] of surfaces) {
        // Die Markenfarbe als Text-Token (cta) steht auf allen Flächen; Statusfarben nur auf neutralen Flächen.
        if (['success', 'warning', 'danger', 'info'].includes(name) && surface === 'primary-light') continue
        expect(contrast(token(name), hex), `${name} auf ${surface}`).toBeGreaterThanOrEqual(4.5)
      }
    },
  )

  it('Weiße Schrift auf Buttons (cta, cta-hover, danger) erreicht 4,5 : 1', () => {
    for (const name of ['cta', 'cta-hover', 'danger', 'danger-hover', 'success', 'secondary', 'dark']) {
      expect(contrast('#ffffff', token(name)), `weiß auf ${name}`).toBeGreaterThanOrEqual(4.5)
    }
  })

  it.each(['success', 'warning', 'danger', 'info'])('Statustext %s auf seiner 10-%%-Tönung erreicht 4,5 : 1', (name) => {
    for (const base of ['background', 'surface']) {
      expect(contrast(token(name), tint(token(name), token(base), 0.1)), `${name} auf ${base}`).toBeGreaterThanOrEqual(4.5)
    }
  })

  it('Rahmen von Bedienelementen (border-strong) erreicht 3 : 1', () => {
    for (const [surface, hex] of surfaces.slice(0, 3)) {
      expect(contrast(token('border-strong'), hex), `border-strong auf ${surface}`).toBeGreaterThanOrEqual(3)
    }
  })

  it('Markenfarbe eignet sich für große Flächen und Symbole (3 : 1) und trägt weiße Symbole', () => {
    expect(contrast(token('primary'), token('background'))).toBeGreaterThanOrEqual(3)
    expect(contrast('#ffffff', token('primary'))).toBeGreaterThanOrEqual(3)
  })

  it('Aktive Elemente mit dunklem Fokusring heben sich ab (3 : 1)', () => {
    expect(contrast(token('dark'), token('background'))).toBeGreaterThanOrEqual(3)
  })

  it('Schriftgrößen: keine Stufe unter 13 px', () => {
    const sizes = [...css.matchAll(/--text-(xs|sm):\s*([\d.]+)rem/g)].map((m) => Number(m[2]) * 16)
    expect(sizes.length).toBeGreaterThan(0)
    expect(Math.min(...sizes)).toBeGreaterThanOrEqual(13)
  })
})
