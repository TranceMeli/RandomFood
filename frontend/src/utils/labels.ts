import type { AllergenId, CourseType, DietFilter, DishDiet, IssueReason, IssueStatus, OrderStatus, PaymentMethod } from '@/types'

export const COURSE_LABELS: Record<CourseType, string> = {
  starter: 'Vorspeise',
  soup: 'Suppe / Zwischengang',
  main: 'Hauptgang',
  dessert: 'Dessert',
}

export const COURSE_EMOJI: Record<CourseType, string> = {
  starter: '🥗',
  soup: '🍲',
  main: '🍽️',
  dessert: '🍰',
}

export const ALLERGEN_LABELS: Record<AllergenId, string> = {
  gluten: 'Gluten',
  milk: 'Milch',
  egg: 'Ei',
  nuts: 'Nüsse',
  fish: 'Fisch',
  shellfish: 'Schalentiere',
  soy: 'Soja',
  sesame: 'Sesam',
  celery: 'Sellerie',
}

export const DIET_LABELS: Record<DishDiet, string> = {
  omnivore: 'Mit Fleisch / Fisch',
  vegetarian: 'Vegetarisch',
  vegan: 'Vegan',
}

export const DIET_FILTER_LABELS: Record<DietFilter, string> = {
  all: 'Alles',
  vegetarian: 'Vegetarisch',
  vegan: 'Vegan',
}

export const ORDER_STATUS_LABELS: Record<OrderStatus, string> = {
  pending: 'Ausstehend',
  confirmed: 'Bestätigt',
  preparing: 'In Vorbereitung',
  ready: 'Bereit zur Lieferung',
  on_the_way: 'Unterwegs',
  delivered: 'Zugestellt',
  cancelled: 'Storniert',
}

export const ISSUE_REASON_LABELS: Record<IssueReason, string> = {
  missing_item: 'Artikel fehlt',
  wrong_item: 'Falsch geliefert',
  late: 'Zu spät',
  quality: 'Kalt oder mangelhaft',
  other: 'Sonstiges',
}

export const ISSUE_STATUS_LABELS: Record<IssueStatus, string> = {
  open: 'In Prüfung',
  approved: 'Erstattet',
  rejected: 'Abgelehnt',
}

export const PAYMENT_LABELS: Record<PaymentMethod, string> = {
  card: 'Kreditkarte (simuliert)',
  paypal: 'PayPal (simuliert)',
  cash: 'Barzahlung bei Lieferung',
}

export const ROLE_LABELS = { customer: 'Kunde', restaurant: 'Restaurant', admin: 'Administrator' } as const

export const WEEKDAY_LABELS = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag']

/** Beschriftung der Statusbuttons für Restaurant und Admin (Zielstatus → Aktion). */
export const STATUS_ACTION_LABELS: Record<OrderStatus, string> = {
  pending: 'Zurücksetzen',
  confirmed: 'Bestätigen',
  preparing: 'Zubereitung starten',
  ready: 'Bereit zur Lieferung',
  on_the_way: 'Unterwegs',
  delivered: 'Zugestellt',
  cancelled: 'Stornieren',
}
