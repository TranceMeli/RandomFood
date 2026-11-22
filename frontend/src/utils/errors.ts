import { isAxiosError } from 'axios'
import { t } from '@/i18n'
import { translateServerMessage } from '@/i18n/serverMessages'

const FIELD_LABELS: Record<string, string> = {
  username: 'Benutzername',
  email: 'E-Mail',
  password: 'Passwort',
  first_name: 'Vorname',
  last_name: 'Nachname',
  phone: 'Telefon',
  name: 'Name',
  price: 'Preis',
  option_groups: 'Auswahlgruppen',
  options: 'Optionen',
  note: 'Anmerkung',
  scheduled_for: 'Wunschzeit',
  tip: 'Trinkgeld',
}

/** Sammelt alle Texte einer (auch verschachtelten) DRF-Fehlerantwort; Feldnamen werden als Vorspann ergänzt. */
function collect(value: unknown, label?: string): string[] {
  if (typeof value === 'string') return [label ? `${t(label)}: ${translateServerMessage(value)}` : translateServerMessage(value)]
  if (Array.isArray(value)) return value.flatMap((v) => collect(v, label))
  if (value && typeof value === 'object') {
    return Object.entries(value as Record<string, unknown>).flatMap(([key, v]) =>
      // Listenindizes, `detail` und `non_field_errors` tragen keinen eigenen Feldnamen.
      collect(v, FIELD_LABELS[key] ?? (/^\d+$/.test(key) || key === 'detail' || key === 'non_field_errors' ? label : undefined)),
    )
  }
  return []
}

/** Macht eine API-Fehlerantwort (DRF) zu einer lesbaren Meldung. */
export function apiErrorMessage(
  error: unknown,
  options: { fallback?: string; unauthorized?: string } = {},
): string {
  const fallback = options.fallback ? t(options.fallback) : t('Etwas ist schiefgelaufen. Bitte versuche es erneut.')
  if (!isAxiosError(error)) return fallback
  if (!error.response) return t('Der Server ist nicht erreichbar.')
  if (error.response.status === 401) return options.unauthorized ? t(options.unauthorized) : t('Bitte melde dich an.')
  if (error.response.status === 429) return t('Zu viele Anfragen. Bitte warte einen Moment.')
  const parts = [...new Set(collect(error.response.data))]
  return parts.length ? parts.join(' ') : fallback
}
