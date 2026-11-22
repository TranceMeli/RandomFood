import { expect, test } from '@playwright/test'
import { fillCartFromRestaurant, fillDeliveryData, login } from './helpers.ts'

test.describe('Rollen und Zugriffsschutz', () => {
  test('Restaurant bestätigt eine Bestellung, der Kunde sieht den neuen Status', async ({ browser }) => {
    // Kunde bestellt.
    const customer = await (await browser.newContext()).newPage()
    await login(customer, 'demo-kunde')
    await expect(customer.getByRole('link', { name: /Konto|demo-kunde/ }).first()).toBeVisible()
    await fillCartFromRestaurant(customer)
    await customer.goto('/checkout')
    await fillDeliveryData(customer)
    await customer.getByRole('button', { name: 'Weiter zu Zeit und Zahlung' }).click()
    await customer.getByRole('button', { name: 'Weiter zur Prüfung' }).click()
    await customer.getByRole('button', { name: 'Bestellung abschließen' }).click()
    await expect(customer.getByRole('heading', { name: 'Danke für deine Bestellung!' })).toBeVisible()
    const reference = (await customer.getByTestId('order-reference').innerText()).trim()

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
    await expect(customer.getByText('Bestätigt').first()).toBeVisible()
  })

  test('Kunden erreichen weder Restaurant- noch Administratorbereich', async ({ page }) => {
    await login(page, 'demo-kunde')
    await expect(page).toHaveURL('/')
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
