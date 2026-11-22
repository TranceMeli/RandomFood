/**
 * Gast-Bestellungen: Der geheime Schlüssel einer Bestellung wird im Browser gemerkt, damit die Seite
 * auch nach einem Neuladen wieder auf die Bestellung zugreifen kann. Er ist nur für diese eine Bestellung gültig.
 */
const KEY = 'randomfood:guest-orders'

type Stored = Record<string, string>

const read = (): Stored => {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(KEY) ?? '{}')
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? (parsed as Stored) : {}
  } catch {
    return {}
  }
}

const write = (value: Stored): void => {
  try {
    localStorage.setItem(KEY, JSON.stringify(value))
  } catch {
    // Speicher nicht verfügbar: Der Link mit Schlüssel bleibt trotzdem nutzbar.
  }
}

export const guestOrders = {
  remember(reference: string, token: string): void {
    const all = read()
    delete all[reference] // neu einsortieren, damit die Reihenfolge „zuletzt“ stimmt
    all[reference] = token
    write(Object.fromEntries(Object.entries(all).slice(-10))) // nur die letzten 10 merken
  },
  tokenFor: (reference: string): string | null => read()[reference] ?? null,
  forget(reference: string): void {
    const all = read()
    delete all[reference]
    write(all)
  },
  /** Zuletzt gemerkte Bestellung (für „Bestellungen“ in der Tab-Leiste bei Gästen). */
  latest(): { reference: string; token: string } | null {
    const last = Object.entries(read()).at(-1)
    return last ? { reference: last[0], token: last[1] } : null
  },
}
