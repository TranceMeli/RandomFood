/**
 * Projiziert Koordinaten auf eine Zeichenfläche (Equirektangular mit Breitengrad-Korrektur).
 * Für ein Stadtgebiet reicht das genau genug und braucht weder Kartenkacheln noch Fremdserver.
 */
export interface GeoPoint {
  id: string
  latitude: number
  longitude: number
}

export interface Projected<T extends GeoPoint> {
  point: T
  /** Position in Prozent der Fläche (0 = links/oben). */
  x: number
  y: number
}

export function projectPoints<T extends GeoPoint>(points: T[], padding = 12): Projected<T>[] {
  if (!points.length) return []
  const lats = points.map((p) => p.latitude)
  const lons = points.map((p) => p.longitude)
  const minLat = Math.min(...lats)
  const maxLat = Math.max(...lats)
  const minLon = Math.min(...lons)
  const maxLon = Math.max(...lons)
  // Ein Längengrad ist weiter oben kürzer: mit cos(Breite) stauchen, damit die Abstände stimmen.
  const lonScale = Math.cos((((minLat + maxLat) / 2) * Math.PI) / 180)
  const width = Math.max((maxLon - minLon) * lonScale, 1e-6)
  const height = Math.max(maxLat - minLat, 1e-6)
  const span = 100 - padding * 2
  const scale = span / Math.max(width, height)
  const offsetX = padding + (span - width * scale) / 2
  const offsetY = padding + (span - height * scale) / 2
  return points.map((point) => ({
    point,
    x: points.length === 1 ? 50 : offsetX + (point.longitude - minLon) * lonScale * scale,
    y: points.length === 1 ? 50 : offsetY + (maxLat - point.latitude) * scale,
  }))
}
