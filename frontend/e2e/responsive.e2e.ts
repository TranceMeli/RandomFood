import { expect, test, type Page } from '@playwright/test'
import { fillCartFromRestaurant } from './helpers.ts'

async function expectNoHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(overflow, 'Seite ist breiter als der Bildschirm').toBeLessThanOrEqual(0)
}

test.describe('Mobile Ansicht @mobil', () => {
  for (const path of ['/', '/restaurants', '/restaurants/bella-italia', '/menu-generator', '/cart', '/login']) {
    test(`${path} läuft nicht über den Rand`, async ({ page }) => {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
      await expectNoHorizontalScroll(page)
    })
  }

  test('Tab-Leiste und Warenkorb-Leiste erscheinen, Kasse ist erreichbar', async ({ page }) => {
    await fillCartFromRestaurant(page)
    await expect(page.getByRole('navigation', { name: 'Bereiche der App' })).toBeVisible()
    await page.goto('/checkout')
    await expect(page.getByRole('heading', { name: 'Kasse' })).toBeVisible()
    await expectNoHorizontalScroll(page)
  })
})

test.describe('Fehlerfälle', () => {
  test('unbekannte Adresse zeigt die 404-Seite', async ({ page }) => {
    await page.goto('/gibt-es-nicht')
    await expect(page.getByRole('heading', { level: 1 })).toContainText(/nicht gefunden|404/i)
  })

  test('unbekanntes Restaurant zeigt eine verständliche Meldung', async ({ page }) => {
    await page.goto('/restaurants/gibt-es-nicht')
    await expect(page.getByText(/nicht gefunden|gibt es nicht/i).first()).toBeVisible()
  })

  test('Serverfehler beim Generieren zeigt eine Meldung statt einer leeren Seite', async ({ page }) => {
    await page.route('**/menu-generator/generate/', (route) => route.fulfill({ status: 500, body: 'kaputt' }))
    await page.goto('/menu-generator')
    await page.getByRole('button', { name: 'Menü generieren' }).click()
    await expect(page.getByRole('alert')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Menü generieren' })).toBeEnabled()
  })

  test('Server nicht erreichbar: Bestellung zeigt einen Fehler und behält den Warenkorb', async ({ page }) => {
    await fillCartFromRestaurant(page)
    await page.goto('/checkout')
    await page.route('**/api/v1/orders/', (route) => route.abort('connectionrefused'))
    await page.getByLabel(/^Name/).fill('Erika Muster')
    await page.getByLabel(/^E-Mail/).fill('erika@example.com')
    await page.getByLabel(/^Telefon/).fill('0301234567')
    await page.getByLabel(/^Straße/).fill('Teststraße 1')
    await page.getByLabel(/^PLZ/).fill('10115')
    await page.getByLabel(/^Ort/).fill('Berlin')
    await page.getByRole('button', { name: 'Weiter zu Zeit und Zahlung' }).click()
    await page.getByRole('button', { name: 'Weiter zur Prüfung' }).click()
    await page.getByRole('button', { name: 'Bestellung abschließen' }).click()
    await expect(page.getByRole('alert').filter({ hasText: /Bestellung|Verbindung|Server/ })).toBeVisible()
    await page.goto('/cart')
    await expect(page.getByRole('link', { name: 'Zur Kasse' })).toBeVisible()
  })
})
