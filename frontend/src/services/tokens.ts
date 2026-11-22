/**
 * Token-Ablage im localStorage.
 * Kompromiss für den Prototyp: localStorage ist per XSS auslesbar. Für Produktion wären
 * httpOnly-Cookies für den Refresh-Token die sicherere Wahl.
 */
const ACCESS = 'randomfood:access'
const REFRESH = 'randomfood:refresh'

const read = (key: string): string | null => {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

const write = (key: string, value: string | null): void => {
  try {
    if (value === null) localStorage.removeItem(key)
    else localStorage.setItem(key, value)
  } catch {
    // Speicher nicht verfügbar: Anmeldung gilt dann nur bis zum Neuladen.
  }
}

export const tokens = {
  get access(): string | null {
    return read(ACCESS)
  },
  get refresh(): string | null {
    return read(REFRESH)
  },
  set(access: string, refresh?: string): void {
    write(ACCESS, access)
    if (refresh) write(REFRESH, refresh)
  },
  clear(): void {
    write(ACCESS, null)
    write(REFRESH, null)
  },
}
