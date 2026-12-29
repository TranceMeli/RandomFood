import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { apiPost, login, placeOrder } from './api.ts'
import { fillCartFromRestaurant } from './helpers.ts'

async function expectNoViolations(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  const summary = results.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length}× ${v.help} → ${v.nodes[0]?.target.join(' ')}`)
  expect(summary, summary.join('\n')).toEqual([])
}

test.describe('Karte', () => {
  test('zwischen Liste und Karte wechseln, Pin öffnet das Restaurant', async ({ page }) => {
    await page.goto('/restaurants')
    await expect(page.getByTestId('map-pin')).toHaveCount(0)
    await page.getByRole('button', { name: 'Karte' }).click()
    await expect(page).toHaveURL(/view=map/)
    await expect(page.getByTestId('map-pin').first()).toBeVisible()
    await expect(page.getByRole('link', { name: /Bella Italia/ }).first()).toBeVisible() // die Liste bleibt darunter
    await expectNoViolations(page)

    await page.getByRole('link', { name: /^Bella Italia, / }).click()
    await expect(page.getByRole('heading', { level: 1, name: 'Bella Italia' })).toBeVisible()
  })

  test('die Kartenansicht folgt den Filtern und lässt sich zurück zur Liste wechseln', async ({ page }) => {
    await page.goto('/restaurants?view=map')
    await expect(page.getByTestId('map-pin').first()).toBeVisible() // erst warten, bis der Katalog geladen ist
    const all = await page.getByTestId('map-pin').count()
    await page.getByLabel('Gratis Lieferung').check()
    await expect(page.getByTestId('map-pin')).not.toHaveCount(all)
    expect(await page.getByTestId('map-pin').count()).toBeLessThan(all)
    await page.getByRole('button', { name: 'Liste' }).click()
    await expect(page.getByTestId('map-pin')).toHaveCount(0)
  })
})

test.describe('Preise', () => {
  test('der Warenkorb zeigt alle Positionen und die Preiszusage', async ({ page }) => {
    await fillCartFromRestaurant(page)
    await page.goto('/cart')
    const summary = page.getByRole('complementary')
    await expect(summary).toContainText('Lieferkosten')
    await expect(summary).toContainText(/Servicegebühr\s*Keine/)
    await expect(summary).toContainText('Keine versteckten Kosten')
    await expect(page.getByRole('link', { name: /^Zur Kasse · \d/ })).toBeVisible()
  })
})

test.describe('Hilfe nach der Lieferung', () => {
  /** Bringt eine Bestellung über die API bis „Zugestellt“. */
  async function deliveredOrder(browser: import('@playwright/test').Browser) {
    const customer = await (await browser.newContext()).newPage()
    await login(customer, 'demo-kunde')
    const { reference } = await placeOrder(customer, 2)
    const owner = await (await browser.newContext()).newPage()
    await login(owner, 'demo-restaurant')
    for (const status of ['confirmed', 'preparing', 'ready', 'on_the_way', 'delivered']) {
      const response = await apiPost(owner, `/orders/${reference}/status/`, { status })
      expect(response.ok(), `${status}: ${await response.text()}`).toBe(true)
    }
    return { customer, owner, reference }
  }

  test('Kunde meldet einen fehlenden Artikel, das Restaurant erstattet', async ({ browser }) => {
    const { customer, owner, reference } = await deliveredOrder(browser)

    await customer.goto(`/orders/${reference}`)
    await expect(customer.getByRole('heading', { name: 'Gab es ein Problem?' })).toBeVisible()
    await customer.getByRole('button', { name: 'Problem melden' }).click()
    await customer.getByRole('button', { name: 'Erstattung anfragen' }).click()
    await expect(customer.getByRole('alert')).toContainText('mindestens einen Artikel') // Pflichtangabe
    await expectNoViolations(customer)
    await customer.getByRole('checkbox', { name: /Pizza Margherita/ }).check()
    await customer.getByLabel('Anmerkung (optional)').fill('Eine Pizza hat gefehlt')
    await customer.getByRole('button', { name: 'Erstattung anfragen' }).click()
    await expect(customer.getByTestId('issue-status')).toHaveText('In Prüfung')

    // Das Restaurant sieht die offene Meldung in der Liste und entscheidet.
    await owner.goto('/restaurant')
    await expect(owner.getByRole('listitem').filter({ hasText: reference }).getByTestId('order-row-issue')).toContainText('Antwort offen')
    await owner.goto(`/orders/${reference}`)
    await owner.getByLabel('Antwort an den Kunden').fill('Tut uns leid, wir erstatten die Pizza.')
    await owner.getByRole('button', { name: 'Erstatten' }).click()
    await expect(owner.getByTestId('issue-status')).toHaveText('Erstattet')

    // Der Kunde sieht Betrag und Antwort.
    await customer.reload()
    await expect(customer.getByTestId('issue-status')).toHaveText('Erstattet')
    await expect(customer.getByTestId('issue-refund')).toContainText('€')
    await expect(customer.getByTestId('issue-panel')).toContainText('Tut uns leid')
    await expectNoViolations(customer)
  })

  test('das Restaurant kann nur mit Begründung ablehnen', async ({ browser }) => {
    const { customer, owner, reference } = await deliveredOrder(browser)
    await customer.goto(`/orders/${reference}`)
    await customer.getByRole('button', { name: 'Problem melden' }).click()
    await customer.getByText('Zu spät', { exact: true }).click()
    await customer.getByRole('button', { name: 'Erstattung anfragen' }).click()
    await expect(customer.getByTestId('issue-status')).toBeVisible()

    await owner.goto(`/orders/${reference}`)
    await owner.getByRole('button', { name: 'Ablehnen' }).click()
    await expect(owner.getByRole('alert')).toContainText('Grund für die Ablehnung')
    await owner.getByLabel('Antwort an den Kunden').fill('Die Lieferzeit wurde eingehalten.')
    await owner.getByRole('button', { name: 'Ablehnen' }).click()
    await expect(owner.getByTestId('issue-status')).toHaveText('Abgelehnt')
  })

  test('bei einer laufenden Bestellung gibt es noch keine Problemmeldung', async ({ page }) => {
    await login(page, 'demo-kunde')
    const { reference } = await placeOrder(page)
    await page.goto(`/orders/${reference}`)
    await expect(page.getByTestId('order-status')).toContainText('Ausstehend')
    await expect(page.getByTestId('issue-panel')).toHaveCount(0)
  })
})
