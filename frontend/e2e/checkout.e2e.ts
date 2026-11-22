import { expect, test } from '@playwright/test'
import { fillCartFromRestaurant, fillDeliveryData } from './helpers.ts'

test.describe('Bestellen als Gast', () => {
  test('bestellen, Status ansehen und stornieren', async ({ page }) => {
    await fillCartFromRestaurant(page)

    await page.goto('/cart')
    await page.getByRole('link', { name: 'Zur Kasse' }).click()
    await expect(page.getByRole('heading', { name: 'Kasse' })).toBeVisible()

    await fillDeliveryData(page)
    await page.getByRole('button', { name: 'Weiter zu Zeit und Zahlung' }).click()
    await page.getByRole('button', { name: 'Weiter zur Prüfung' }).click()
    await expect(page.getByRole('heading', { name: 'Bitte prüfe deine Bestellung' })).toBeVisible()
    await page.getByRole('button', { name: 'Bestellung abschließen' }).click()

    await expect(page.getByRole('heading', { name: 'Danke für deine Bestellung!' })).toBeVisible()
    await expect(page).toHaveURL(/\/orders\/RF-.+\?token=/)
    await expect(page.getByTestId('order-reference')).toContainText('RF-')

    // Der Link mit Schlüssel funktioniert auch ohne gemerkten Browserzustand.
    const url = page.url()
    await page.evaluate(() => localStorage.clear())
    await page.goto(url)
    await expect(page.getByTestId('order-reference')).toBeVisible()

    await page.getByRole('button', { name: 'Bestellung stornieren' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Bestellung stornieren' }).click()
    await expect(page.getByRole('heading', { name: 'Bestellung storniert' })).toBeVisible()
  })

  test('Bestellung ohne Schlüssel bleibt verborgen', async ({ page }) => {
    await page.goto('/orders/RF-DOESNOTEXIST')
    await expect(page.getByRole('heading', { name: 'Bestellung nicht gefunden' })).toBeVisible()
  })

  test('leere Pflichtfelder verhindern das Weiterkommen', async ({ page }) => {
    await fillCartFromRestaurant(page)
    await page.goto('/checkout')
    await page.getByRole('button', { name: 'Weiter zu Zeit und Zahlung' }).click()
    await expect(page.getByRole('heading', { name: 'Kasse' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Weiter zur Prüfung' })).toHaveCount(0)
  })
})
