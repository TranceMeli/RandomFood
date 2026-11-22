import { AxiosError, type AxiosResponse } from 'axios'
import { describe, expect, it } from 'vitest'
import { apiErrorMessage } from './errors'

const failure = (status: number, data: unknown) =>
  new AxiosError('x', 'ERR', undefined, undefined, { status, data } as AxiosResponse)

describe('apiErrorMessage', () => {
  it('liest einfache Feldfehler mit Feldnamen', () => {
    expect(apiErrorMessage(failure(400, { email: ['Ungültig.'], password: ['Zu kurz.'] }))).toBe('E-Mail: Ungültig. Passwort: Zu kurz.')
  })

  it('liest verschachtelte Fehler (Auswahlgruppen) und lässt Listenindizes weg', () => {
    const data = { option_groups: [{}, { non_field_errors: ['Die Standardoption einer Pflichtgruppe darf nichts kosten.'] }] }
    expect(apiErrorMessage(failure(400, data))).toBe('Auswahlgruppen: Die Standardoption einer Pflichtgruppe darf nichts kosten.')
  })

  it('liest detail-Meldungen und entfernt Doppelte', () => {
    expect(apiErrorMessage(failure(409, { detail: 'Nicht mehr verfügbar: Lasagne.' }))).toBe('Nicht mehr verfügbar: Lasagne.')
    expect(apiErrorMessage(failure(400, { a: ['Gleich.'], b: ['Gleich.'] }))).toBe('Gleich.')
  })

  it('kennt Sonderfälle und Fallbacks', () => {
    expect(apiErrorMessage(failure(401, {}), { unauthorized: 'Falsches Passwort.' })).toBe('Falsches Passwort.')
    expect(apiErrorMessage(failure(429, {}))).toContain('Zu viele')
    expect(apiErrorMessage(failure(500, '<html>'), { fallback: 'Ups.' })).toBe('<html>')
    expect(apiErrorMessage(failure(500, null), { fallback: 'Ups.' })).toBe('Ups.')
    expect(apiErrorMessage(new Error('x'))).toContain('schiefgelaufen')
    expect(apiErrorMessage(new AxiosError('offline'))).toBe('Der Server ist nicht erreichbar.')
  })
})
