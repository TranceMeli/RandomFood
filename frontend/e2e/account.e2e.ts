import { expect, test } from '@playwright/test'
import { apiPost, login, placeOrder } from './api.ts'
import { fillCartFromRestaurant } from './helpers.ts'

const PASSWORD = 's3cret-Pass-123'
const unique = () => `e2e-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`

test.describe('Konto: Registrierung, Anmeldung und eigene Daten', () => {
  test('registrieren, Profil ändern, abmelden und wieder anmelden', async ({ page }) => {
    const username = unique()
    await page.goto('/login?mode=register')
    await page.getByLabel(/^Benutzername/).fill(username)
    await page.getByLabel(/^E-Mail/).fill(`${username}@example.com`)
    await page.getByLabel(/^Passwort/).fill(PASSWORD)
    await page.getByRole('button', { name: 'Konto erstellen' }).click()
    await expect(page.getByTestId('nav-user')).toHaveText(username, { timeout: 15_000 })

    await page.goto('/account')
    await page.getByLabel('Vorname').fill('Erika')
    await page.getByRole('button', { name: 'Speichern' }).click()
    await expect(page.getByText('Profil gespeichert')).toBeVisible()

    await page.getByRole('button', { name: 'Abmelden' }).click()
    await expect(page.getByRole('link', { name: 'Anmelden' }).first()).toBeVisible()
    await page.goto('/account')
    await expect(page).toHaveURL(/\/login/)

    await page.getByLabel(/^Benutzername oder E-Mail/).fill(`${username}@example.com`)
    await page.getByLabel(/^Passwort/).fill(PASSWORD)
    await page.getByRole('button', { name: 'Anmelden', exact: true }).last().click()
    await expect(page.getByTestId('nav-user')).toHaveText('Erika', { timeout: 15_000 })
  })

  test('Registrierung zeigt Fehler bei schwachem Passwort und vergebenem Namen', async ({ page }) => {
    await page.goto('/login?mode=register')
    await page.getByLabel(/^Benutzername/).fill('demo-kunde')
    await page.getByLabel(/^E-Mail/).fill('neu@example.com')
    await page.getByLabel(/^Passwort/).fill('12345678')
    await page.getByRole('button', { name: 'Konto erstellen' }).click()
    await expect(page.getByRole('alert')).toBeVisible({ timeout: 15_000 })
    await expect(page).toHaveURL(/\/login/)
  })

  test('Favoriten bleiben nach dem Neuladen erhalten', async ({ page }) => {
    await login(page, 'demo-kunde')

    await page.goto('/restaurants/bella-italia')
    const card = page.getByRole('article').filter({ hasText: 'Pizza Margherita' }).first()
    await card.getByRole('button', { name: 'Zu Favoriten hinzufügen' }).click()
    await expect(card.getByRole('button', { name: 'Aus Favoriten entfernen' })).toBeVisible()

    await page.goto('/favorites')
    await expect(page.getByText('Pizza Margherita')).toBeVisible()
    await page.reload()
    await expect(page.getByText('Pizza Margherita')).toBeVisible()

    // aufräumen: der Test soll beim nächsten Lauf denselben Ausgangszustand vorfinden
    await page.getByRole('button', { name: 'Aus Favoriten entfernen' }).first().click()
    await expect(page.getByText('Noch keine Favoriten')).toBeVisible()
  })

  test('Adresse anlegen und mit Bestätigung löschen', async ({ page }) => {
    const username = unique()
    expect((await apiPost(page, '/auth/register/', { username, email: `${username}@example.com`, password: PASSWORD })).status()).toBe(201)
    await login(page, username, PASSWORD)

    await page.goto('/account/addresses')
    await page.getByRole('button', { name: 'Adresse hinzufügen' }).click()
    await page.getByLabel(/^Straße/).fill('Musterweg 7')
    await page.getByLabel(/^PLZ/).fill('10115')
    await page.getByLabel(/^Ort/).fill('Berlin')
    await page.getByRole('button', { name: 'Speichern' }).click()
    await expect(page.getByText('Musterweg 7')).toBeVisible()

    await page.getByRole('button', { name: /Musterweg 7 löschen/ }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Adresse löschen' }).click()
    await expect(page.getByText('Musterweg 7')).toBeHidden()
    await expect(page.getByText('Noch keine Adresse')).toBeVisible()
  })

  test('Eine fremde Bestellung ist für angemeldete Kunden weder sichtbar noch abrufbar', async ({ page, browser }) => {
    // Ein Gast bestellt …
    const guest = await (await browser.newContext()).newPage()
    const { reference } = await placeOrder(guest)

    // … und demo-kunde kommt weder über die Liste noch über die Adresse an diese Bestellung.
    await login(page, 'demo-kunde')
    await page.goto('/account/orders')
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
    await expect(page.getByText(reference)).toHaveCount(0)
    await page.goto(`/orders/${reference}`)
    await expect(page.getByRole('heading', { name: 'Bestellung nicht gefunden' })).toBeVisible()
  })
})

test.describe('Kein Browser-Speicher', () => {
  test('Warenkorb überlebt das Neuladen, ohne dass localStorage genutzt wird', async ({ page }) => {
    await fillCartFromRestaurant(page)
    await page.goto('/cart')
    await expect(page.getByRole('link', { name: 'Zur Kasse' })).toBeVisible()
    await page.waitForTimeout(600) // Speichern in der Session ist gebündelt (300 ms)
    await page.reload()
    await expect(page.getByRole('link', { name: 'Zur Kasse' })).toBeVisible()
    // Einzige Ausnahme: Vue Router merkt sich Scrollpositionen in sessionStorage (keine Nutzerdaten).
    const keys = await page.evaluate(() => ({ local: Object.keys(localStorage), session: Object.keys(sessionStorage) }))
    expect(keys.local).toEqual([])
    expect(keys.session.filter((k) => k !== 'vue-router:scroll')).toEqual([])
  })
})
