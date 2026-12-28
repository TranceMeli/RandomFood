import { expect, test, type Page } from '@playwright/test'
import { login } from './helpers.ts'

const unique = () => `Testgericht ${Date.now().toString(36)}`

async function openMenu(page: Page) {
  await login(page, 'demo-restaurant')
  await page.goto('/restaurant')
  await expect(page.getByRole('heading', { name: 'Restaurant-Dashboard' })).toBeVisible()
  await page.getByRole('tab', { name: 'Speisekarte' }).click().catch(async () => page.getByRole('button', { name: 'Speisekarte' }).click())
}

test.describe('Restaurant-Dashboard: Speisekarte verwalten', () => {
  test('Gericht anlegen, Preis ändern, ausblenden und löschen wirkt sich auf die öffentliche Seite aus', async ({ page, browser }) => {
    const name = unique()
    const publicPage = await (await browser.newContext()).newPage()
    await openMenu(page)
    const row = page.getByTestId('dish-list').getByRole('listitem').filter({ hasText: name })
    const publicCard = publicPage.getByRole('article').filter({ hasText: name })

    // Anlegen
    await page.getByRole('button', { name: 'Gericht hinzufügen' }).click()
    await page.getByLabel('Name').fill(name)
    await page.getByLabel('Beschreibung').fill('Nur für den Test')
    await page.getByLabel('Preis (€)').fill('9.50')
    await page.getByRole('dialog').getByRole('button', { name: 'Speichern' }).click()
    await expect(row).toBeVisible()

    await publicPage.goto('/restaurants/bella-italia')
    await expect(publicCard.first()).toBeVisible()

    // Preis ändern (Enter übernimmt den Wert)
    const price = page.getByRole('textbox', { name: `Preis von ${name}` })
    await price.fill('11,20')
    await price.press('Enter')
    await expect(page.getByText(`Preis von ${name} geändert`)).toBeVisible()
    await publicPage.reload()
    await expect(publicCard.first()).toContainText('11,20')

    // Ausblenden: Ausverkauft sichtbar, bestellen nicht mehr möglich
    await page.getByRole('switch', { name: `${name} verfügbar` }).click()
    await expect(page.getByRole('switch', { name: `${name} verfügbar` })).toHaveAttribute('aria-checked', 'false')
    await publicPage.reload()
    await expect(publicCard.first()).toContainText('Nicht verfügbar')
    await expect(publicCard.first().getByRole('button', { name: /auswählen$/ })).toHaveCount(0)

    // Löschen mit Bestätigung
    await page.getByRole('button', { name: `${name} entfernen` }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Gericht entfernen' }).click()
    await expect(row).toHaveCount(0)
    await publicPage.reload()
    await expect(publicCard).toHaveCount(0)
  })

  test('ungültiger Preis wird nicht übernommen', async ({ page }) => {
    await openMenu(page)
    await page.getByRole('button', { name: 'Gericht hinzufügen' }).click()
    await page.getByLabel('Name').fill(unique())
    await page.getByLabel('Preis (€)').fill('0')
    await page.getByRole('dialog').getByRole('button', { name: 'Speichern' }).click()
    await expect(page.getByRole('dialog')).toBeVisible() // bleibt offen, das Formular prüft Pflichtfeld und Mindestpreis
  })
})
