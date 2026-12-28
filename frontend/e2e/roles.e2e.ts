import { expect, test } from '@playwright/test'
import { login, placeOrder } from './api.ts'

test.describe('Rollen und Zugriffsschutz', () => {
  test('Restaurant bestätigt eine Bestellung, der Kunde sieht den neuen Status', async ({ browser }) => {
    // Kunde bestellt (die Bestellstrecke selbst prüfen die Checkout-Tests; hier geht es um die Rollen).
    const customer = await (await browser.newContext()).newPage()
    await login(customer, 'demo-kunde')
    const { reference } = await placeOrder(customer)
    await customer.goto(`/orders/${reference}`)
    await expect(customer.getByTestId('order-status')).toContainText('Ausstehend')

    // Restaurant bestätigt.
    const owner = await (await browser.newContext()).newPage()
    await login(owner, 'demo-restaurant')
    await owner.goto('/restaurant')
    await expect(owner.getByRole('heading', { name: 'Restaurant-Dashboard' })).toBeVisible()
    const row = owner.getByRole('listitem').filter({ hasText: reference })
    await expect(row).toBeVisible()
    await row.getByRole('button', { name: 'Bestätigen' }).click()
    await expect(row.getByTestId('order-row-status')).toContainText('Bestätigt')

    // Kunde sieht den Status nach dem Neuladen.
    await customer.reload()
    await expect(customer.getByTestId('order-status')).toContainText('Bestätigt')
  })

  test('Kunden erreichen weder Restaurant- noch Administratorbereich', async ({ page }) => {
    await login(page, 'demo-kunde')
    await page.goto('/restaurant')
    await expect(page).toHaveURL(/\/account$/)
    await page.goto('/admin/users')
    await expect(page).toHaveURL(/\/account$/)
  })

  test('geschützte Seiten leiten Gäste zur Anmeldung', async ({ page }) => {
    await page.goto('/account/orders')
    await expect(page).toHaveURL(/\/login\?redirect=/)
  })

  test('falsche Zugangsdaten zeigen eine verständliche Meldung', async ({ page }) => {
    await page.goto('/login')
    await page.getByLabel(/^Benutzername oder E-Mail/).fill('demo-kunde')
    await page.getByLabel(/^Passwort/).fill('falsches-passwort')
    await page.getByRole('button', { name: 'Anmelden', exact: true }).last().click()
    await expect(page.getByText('Benutzername/E-Mail oder Passwort ist falsch.')).toBeVisible({ timeout: 15_000 })
  })
})
