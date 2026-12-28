import { randomUUID } from 'node:crypto'
import { expect, type Page } from '@playwright/test'
import { apiURL } from './env.ts'

export const DEMO_PASSWORD = 'demo-pass-1234'

/**
 * Meldet über die API an statt über das Formular: schneller und unabhängig vom Aussehen der Seite.
 * Der Browser-Kontext bekommt dieselben httpOnly-Cookies wie bei einer echten Anmeldung.
 */
export async function login(page: Page, username: string, password = DEMO_PASSWORD) {
  const response = await page.request.post(`${apiURL}/auth/token/`, { data: { username, password } })
  expect(response.ok(), `Anmeldung von ${username}`).toBe(true)
}

/** Ändernde Anfrage mit CSRF-Token, wie es die App macht. */
export async function apiPost(page: Page, path: string, data: unknown) {
  const { csrfToken } = (await (await page.request.get(`${apiURL}/auth/csrf/`)).json()) as { csrfToken: string }
  return page.request.post(`${apiURL}${path}`, { data, headers: { 'X-CSRFToken': csrfToken } })
}

/** Legt eine Bestellung über die API an (angemeldet oder als Gast, je nach Cookies des Kontexts). */
export async function placeOrder(page: Page, quantity = 2): Promise<{ reference: string; token: string | null }> {
  const items = (await (await page.request.get(`${apiURL}/menu-items/?restaurant=bella-italia`)).json()) as { id: number; name: string }[]
  const dish = items.find((i) => i.name === 'Pizza Margherita')
  const response = await apiPost(page, '/orders/', {
    lines: [{ type: 'dish', dish: dish?.id, quantity }],
    delivery: { name: 'Erika Muster', email: 'erika@example.com', phone: '0301234567', street: 'Teststraße 1', zip_code: '10115', city: 'Berlin' },
    payment_method: 'cash',
    idempotency_key: randomUUID(),
  })
  expect(response.status(), await response.text()).toBe(201)
  const body = (await response.json()) as { id: string; access_token: string | null }
  return { reference: body.id, token: body.access_token }
}
