import { describe, expect, it } from 'vitest'
import { projectPoints } from './mapProjection'

const p = (id: string, latitude: number, longitude: number) => ({ id, latitude, longitude })

describe('Kartenprojektion', () => {
  it('liefert nichts für keine Punkte und die Mitte für einen einzelnen', () => {
    expect(projectPoints([])).toEqual([])
    expect(projectPoints([p('a', 52.5, 13.4)])).toMatchObject([{ x: 50, y: 50 }])
  })

  it('setzt Norden oben und Westen links', () => {
    const [nw, se] = projectPoints([p('nw', 52.6, 13.3), p('se', 52.4, 13.5)])
    expect(nw!.x).toBeLessThan(se!.x)
    expect(nw!.y).toBeLessThan(se!.y)
  })

  it('hält alle Punkte innerhalb der Fläche mit Rand', () => {
    const points = projectPoints([p('a', 52.4929, 13.3500), p('b', 52.544, 13.4785), p('c', 52.5, 13.4)], 10)
    for (const { x, y } of points) {
      expect(x).toBeGreaterThanOrEqual(10)
      expect(x).toBeLessThanOrEqual(90)
      expect(y).toBeGreaterThanOrEqual(10)
      expect(y).toBeLessThanOrEqual(90)
    }
  })

  it('verzerrt die Fläche nicht: gleiche Abstände in Metern bleiben gleich lang', () => {
    // 0,01° Breite ≈ 1,11 km; 0,01° Länge ≈ 0,68 km bei 52,5° N
    const [a, b, c] = projectPoints([p('a', 52.5, 13.4), p('b', 52.51, 13.4), p('c', 52.5, 13.4163)])
    const north = Math.hypot(a!.x - b!.x, a!.y - b!.y)
    const east = Math.hypot(a!.x - c!.x, a!.y - c!.y)
    expect(east / north).toBeCloseTo(1, 1)
  })

  it('verträgt Punkte am selben Ort', () => {
    const points = projectPoints([p('a', 52.5, 13.4), p('b', 52.5, 13.4)])
    expect(points.every((q) => Number.isFinite(q.x) && Number.isFinite(q.y))).toBe(true)
  })
})
