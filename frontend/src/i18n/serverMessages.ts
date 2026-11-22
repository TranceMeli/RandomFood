import { locale, t } from './index'

type Rule = [RegExp, (match: RegExpExecArray) => string]

/** Betrag aus einer deutschen Servermeldung („12,50“ oder „12.50“) im englischen Format. */
const money = (value: string | undefined): string => `€${(value ?? '').replace(',', '.')}`

/** Namen in Meldungen (Gerichte, Optionen) bleiben unverändert; Gang- und Statusnamen sind feste Begriffe. */
const term = (value: string | undefined): string => t(value ?? '')

/** Meldungen mit Namen oder Zahlen, die sich nicht als fester Text nachschlagen lassen. */
const RULES: Rule[] = [
  [/^Die Wunschzeit muss mindestens (\d+) Minuten in der Zukunft liegen\.$/, (m) => `The requested time must be at least ${m[1]} minutes in the future.`],
  [/^Nicht mehr verfügbar: (.+)\.$/, (m) => `No longer available: ${m[1]}.`],
  [/^Unbekannte Gerichte: (.+)\.$/, (m) => `Unknown dishes: ${m[1]}.`],
  [/^Unbekannte Option für „(.+)“: (.+)\.$/, (m) => `Unknown option for “${m[1]}”: ${m[2]}.`],
  [/^Bitte wähle bei „(.+)“ eine Option für „(.+)“\.$/, (m) => `Please choose an option for “${m[2]}” on “${m[1]}”.`],
  [/^Bei „(.+)“ sind für „(.+)“ höchstens (\d+) Optionen möglich\.$/, (m) => `For “${m[2]}” on “${m[1]}”, at most ${m[3]} options are allowed.`],
  [/^„(.+)“ kann nicht in einem Menü bestellt werden\.$/, (m) => `“${m[1]}” cannot be ordered as part of a menu.`],
  [/^(\d+)-Gänge-Menü$/, (m) => `${m[1]}-course menu`],
  [
    /^Das Restaurant hat gerade geschlossen(?: \((.+)\))?\. Wähle eine Wunschzeit innerhalb der Öffnungszeiten\.$/,
    (m) => `The restaurant is currently closed${m[1] ? ` (${translateServerMessage(m[1])})` : ''}. Choose a requested time within opening hours.`,
  ],
  [
    /^Der Mindestbestellwert von ([\d.,]+) € ist nicht erreicht \(es fehlen ([\d.,]+) €\)\.$/,
    (m) => `The minimum order value of ${money(m[1])} has not been reached (${money(m[2])} missing).`,
  ],
  [/^Mindestbestellwert noch nicht erreicht \(es fehlen ([\d.,]+) €\)\.$/, (m) => `Minimum order value not reached yet (${money(m[1])} missing).`],
  [/^Der Wechsel von „(.+)“ zu „(.+)“ ist nicht (?:erlaubt|möglich)\.$/, (m) => `Changing from “${term(m[1])}” to “${term(m[2])}” is not allowed.`],
  [/^„(.+)“ ist aktuell nicht verfügbar\.$/, (m) => `“${m[1]}” is currently unavailable.`],
  [/^„(.+)“ passt nicht mehr zu deinen Einstellungen\.$/, (m) => `“${m[1]}” no longer matches your settings.`],
  [
    /^Mit ([\d.,]+) € pro Person lässt sich kein vollständiges Menü zusammenstellen\. Das günstigste passende Menü kostet ([\d.,]+) €\.$/,
    (m) => `No complete menu is possible with ${money(m[1])} per person. The cheapest matching menu costs ${money(m[2])}.`,
  ],
  [/^Erhöhe das Budget auf mindestens (\d+) €\.$/, (m) => `Raise the budget to at least €${m[1]}.`],
  [/^Mit diesen Einstellungen gibt es keinen verfügbaren Gang „(.+)“\.$/, (m) => `With these settings there is no available course “${term(m[1])}”.`],
  [/^Für „(.+)“ gibt es in diesem Restaurant keine passende Alternative\.$/, (m) => `There is no matching alternative for “${term(m[1])}” in this restaurant.`],
  [/^Du kannst höchstens (\d+) Menüs speichern\.$/, (m) => `You can save at most ${m[1]} menus.`],
  [/^Du kannst höchstens (\d+) Favoriten speichern\.$/, (m) => `You can save at most ${m[1]} favourites.`],
  [/^Gericht (\d+) gehört nicht zu diesem Restaurant\.$/, (m) => `Dish ${m[1]} does not belong to this restaurant.`],
  [/^Bei einer Pflichtgruppe müssen genau (\d+) Standardoption\(en\) markiert sein\.$/, (m) => `A required group must have exactly ${m[1]} default option(s) marked.`],
  [/^(Heute|Morgen|Mo|Di|Mi|Do|Fr|Sa|So) ab (\d{1,2}:\d{2})$/, (m) => `${t(m[1] ?? '')} from ${m[2]}`],
]

/**
 * Das Backend liefert deutsche Meldungen. Auf Englisch werden bekannte Texte übersetzt
 * (fester Text im Wörterbuch oder per Muster), unbekannte bleiben unverändert.
 */
export function translateServerMessage(message: string): string {
  if (locale.value === 'de') return message
  for (const [pattern, build] of RULES) {
    const match = pattern.exec(message)
    if (match) return build(match)
  }
  return t(message)
}
