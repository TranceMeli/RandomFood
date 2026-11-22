import { intlLocale } from '@/i18n'

const formatters = new Map<string, Intl.NumberFormat>()

export const formatPrice = (value: number): string => {
  const tag = intlLocale.value
  let formatter = formatters.get(tag)
  if (!formatter) {
    formatter = new Intl.NumberFormat(tag, { style: 'currency', currency: 'EUR' })
    formatters.set(tag, formatter)
  }
  return formatter.format(value)
}

/** Rundet auf Cent, um Fließkomma-Rauschen bei Summen zu vermeiden. */
export const round2 = (value: number): number => Math.round((value + Number.EPSILON) * 100) / 100
