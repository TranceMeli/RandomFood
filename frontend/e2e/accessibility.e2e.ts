import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { login, placeOrder } from './api.ts'
import { fillCartFromRestaurant } from './helpers.ts'

/** Automatische Prüfung nach WCAG 2.2 A/AA. Sie findet nur einen Teil der Probleme; Tastatur und Screenreader bleiben Handarbeit. */
async function expectNoViolations(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  const summary = results.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length}× ${v.help} → ${v.nodes[0]?.target.join(' ')}`)
  expect(summary, summary.join('\n')).toEqual([])
}

test.describe('Barrierefreiheit (axe)', () => {
  for (const [name, path] of [
    ['Startseite', '/'],
    ['Restaurantliste', '/restaurants'],
    ['Restaurantseite', '/restaurants/bella-italia'],
    ['Anmeldung', '/login'],
    ['leerer Warenkorb', '/cart'],
  ] as const) {
    test(`${name} hat keine Verstöße`, async ({ page }) => {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
      await expectNoViolations(page)
    })
  }

  test('Menügenerator mit Ergebnis hat keine Verstöße', async ({ page }) => {
    await page.goto('/menu-generator')
    await page.getByRole('button', { name: 'Menü generieren' }).click()
    await expect(page.getByRole('heading', { name: 'Dein Menü' })).toBeVisible()
    await expectNoViolations(page)
  })

  test('Gerichtdetail-Dialog hat keine Verstöße', async ({ page }) => {
    await page.goto('/restaurants/bella-italia')
    await page.getByRole('button', { name: /auswählen$/ }).first().click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await expectNoViolations(page)
  })

  test('Kasse und Bestellung haben keine Verstöße', async ({ page }) => {
    await fillCartFromRestaurant(page)
    await page.goto('/cart')
    await expect(page.getByRole('heading', { name: 'Warenkorb' })).toBeVisible()
    await expectNoViolations(page)
    await page.goto('/checkout')
    await expect(page.getByRole('heading', { name: 'Kasse' })).toBeVisible()
    await expectNoViolations(page)
  })

  test('Restaurant-Dashboard hat keine Verstöße', async ({ page }) => {
    await login(page, 'demo-restaurant')
    await page.goto('/restaurant')
    await expect(page.getByRole('heading', { name: 'Restaurant-Dashboard' })).toBeVisible()
    await expectNoViolations(page)
  })

  test('Konto-Bereich hat keine Verstöße', async ({ page }) => {
    await login(page, 'demo-kunde')
    await page.goto('/account/addresses')
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
    await expectNoViolations(page)
  })

  test('englische Oberfläche hat keine Verstöße', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('randomfood.locale', 'en'))
    await page.goto('/restaurants/bella-italia')
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expectNoViolations(page)
  })
})

test.describe('Tastaturbedienung', () => {
  test('Skip-Link ist der erste Tab-Stopp und springt zum Inhalt', async ({ page }) => {
    await page.goto('/')
    await page.keyboard.press('Tab')
    const skip = page.getByRole('link', { name: 'Zum Inhalt springen' })
    await expect(skip).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL(/#main$/)
  })

  test('Dialog fängt den Fokus, schließt mit Escape und gibt den Fokus zurück', async ({ page }) => {
    await page.goto('/restaurants/bella-italia')
    const opener = page.getByRole('button', { name: /auswählen$/ }).first()
    await opener.focus()
    await page.keyboard.press('Enter')
    const dialog = page.getByRole('dialog')
    await expect(dialog).toBeVisible()
    for (let i = 0; i < 25; i++) {
      await page.keyboard.press('Tab')
      expect(await dialog.evaluate((d) => d.contains(document.activeElement))).toBe(true)
    }
    await page.keyboard.press('Escape')
    await expect(dialog).toBeHidden()
    await expect(opener).toBeFocused()
  })

  test('nach einem Seitenwechsel steht der Fokus im Inhalt und der Titel folgt der Überschrift', async ({ page }) => {
    await page.goto('/')
    await page.getByRole('link', { name: 'Restaurants', exact: true }).first().click()
    await expect(page.getByRole('heading', { level: 1, name: 'Restaurants' })).toBeVisible()
    await expect(page).toHaveTitle(/Restaurants – RandomFood/)
    expect(await page.evaluate(() => document.activeElement?.id)).toBe('main')
  })

  test('Bestätigungsdialog fokussiert bei zerstörerischen Aktionen „Abbrechen“', async ({ page }) => {
    const { reference, token } = await placeOrder(page)
    await page.goto(`/orders/${reference}?token=${token}`)
    await page.getByRole('button', { name: 'Bestellung stornieren' }).click()
    await expect(page.getByRole('dialog').getByRole('button', { name: 'Abbrechen' })).toBeFocused()
    await page.keyboard.press('Enter') // ein versehentliches Enter darf nichts stornieren
    await expect(page.getByRole('dialog')).toBeHidden()
    await expect(page.getByTestId('order-status')).toContainText('Ausstehend')
  })
})
