import { expect, test } from '@playwright/test'

test.describe('Sprachumschaltung', () => {
  test('wechselt zwischen Deutsch und Englisch und merkt sich die Wahl', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByRole('link', { name: 'Warenkorb' }).first()).toBeVisible()
    await expect(page.locator('html')).toHaveAttribute('lang', 'de')

    await page.getByRole('button', { name: 'English' }).first().click()
    await expect(page.locator('html')).toHaveAttribute('lang', 'en')
    await expect(page.getByRole('link', { name: 'Cart' }).first()).toBeVisible()
    await expect(page.getByRole('navigation', { name: 'Main navigation' })).toBeVisible()

    await page.reload()
    await expect(page.getByRole('link', { name: 'Cart' }).first()).toBeVisible()

    await page.getByRole('button', { name: 'Deutsch' }).first().click()
    await expect(page.getByRole('link', { name: 'Warenkorb' }).first()).toBeVisible()
  })

  test('englische Fehlermeldung des Generators bei zu kleinem Budget', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('randomfood.locale', 'en'))
    await page.goto('/menu-generator')
    await page.getByLabel('Budget per person').fill('10')
    await page.getByRole('button', { name: '4 courses' }).click()
    await page.getByRole('button', { name: 'Generate menu' }).click()
    await expect(page.getByRole('alert').filter({ hasText: 'What you can do' })).toContainText('No complete menu is possible')
  })
})
