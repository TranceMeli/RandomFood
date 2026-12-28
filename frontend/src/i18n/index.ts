import { computed, ref } from 'vue'
import type { App } from 'vue'
import { catalogEn } from './catalogEn'
import { en } from './en'

export type Locale = 'de' | 'en'

const COOKIE = 'rf_lang'

function initialLocale(): Locale {
  if (import.meta.env.MODE === 'test') return 'de' // Unit-Tests prüfen die deutschen Texte
  // Die Sprache ist kein Geheimnis und steht in einem normalen Cookie (kein localStorage).
  const stored = typeof document !== 'undefined' ? /(?:^|;\s*)rf_lang=(de|en)/.exec(document.cookie)?.[1] : undefined
  if (stored === 'de' || stored === 'en') return stored
  return typeof navigator !== 'undefined' && navigator.language?.toLowerCase().startsWith('de') ? 'de' : 'en'
}

export const locale = ref<Locale>(initialLocale())

/** Sprachtag für Intl-Formatierung (Datum, Uhrzeit, Währung). */
export const intlLocale = computed(() => (locale.value === 'de' ? 'de-DE' : 'en-GB'))

export function setLocale(next: Locale): void {
  locale.value = next
  if (typeof document !== 'undefined') document.documentElement.lang = next
  if (typeof document !== 'undefined') document.cookie = `${COOKIE}=${next}; Max-Age=31536000; Path=/; SameSite=Lax`
}

/**
 * Übersetzt Texte der Beispieldaten (Gerichtnamen, Beschreibungen, Optionen). Anders als `t` gibt es keine
 * Warnung, wenn ein Text fehlt: Eigennamen wie „Pizza Margherita“ bleiben absichtlich unübersetzt.
 */
export function tc(text: string | null | undefined): string {
  if (!text) return ''
  return locale.value === 'en' ? (catalogEn[text] ?? en[text] ?? text) : text
}

const warned = new Set<string>()

/**
 * Übersetzt einen deutschen Quelltext. Der deutsche Text ist zugleich der Schlüssel; für Englisch
 * wird er im Wörterbuch (`en.ts`) nachgeschlagen. Fehlt ein Eintrag, bleibt der deutsche Text stehen.
 * Platzhalter in geschweiften Klammern (`{name}`) werden aus `params` ersetzt.
 */
export function t(source: string, params?: Record<string, string | number | null | undefined>): string {
  let text = source
  if (locale.value === 'en') {
    const translated = en[source]
    if (translated === undefined) {
      if (import.meta.env.DEV && !warned.has(source)) {
        warned.add(source)
        console.warn(`[i18n] Englische Übersetzung fehlt: "${source}"`)
      }
    } else {
      text = translated
    }
  }
  return params ? text.replace(/\{(\w+)\}/g, (match, key: string) => (key in params ? String(params[key] ?? '') : match)) : text
}

export const i18nPlugin = {
  install(app: App) {
    app.config.globalProperties.$t = t
    app.config.globalProperties.$tc = tc
    document.documentElement.lang = locale.value
  },
}

declare module 'vue' {
  interface ComponentCustomProperties {
    $t: typeof t
    $tc: typeof tc
  }
}
