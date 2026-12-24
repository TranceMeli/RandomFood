import { expect, test } from '@playwright/test'

test.describe('Menügenerator', () => {
  test('stellt ein Menü zusammen, fixiert einen Gang und legt es in den Warenkorb', async ({ page }) => {
    await page.goto('/menu-generator')
    await page.getByRole('button', { name: 'Menü generieren' }).click()

    await expect(page.getByRole('heading', { name: 'Dein Menü' })).toBeVisible()
    await expect(page.getByText('Menüpreis pro Person')).toBeVisible()

    // Hauptgang fixieren, Vorspeise tauschen: der fixierte Gang darf sich nicht ändern.
    const mainRow = page.getByRole('listitem').filter({ has: page.getByRole('button', { name: /Hauptgang (fixieren|entsperren)/ }) })
    const mainBefore = await mainRow.getByRole('heading').innerText()
    await page.getByRole('button', { name: 'Hauptgang fixieren' }).click()
    await expect(page.getByRole('button', { name: 'Hauptgang entsperren' })).toBeVisible()
    await page.getByRole('button', { name: 'Vorspeise austauschen' }).click()
    await expect(page.getByRole('button', { name: 'Vorspeise austauschen' })).toBeEnabled()
    expect(await mainRow.getByRole('heading').innerText()).toBe(mainBefore)

    await page.getByRole('button', { name: /Menü in den Warenkorb/ }).click()
    await page.goto('/cart')
    await expect(page.getByRole('heading', { name: 'Warenkorb' })).toBeVisible()
    await expect(page.getByRole('link', { name: 'Zur Kasse' })).toBeVisible()
  })

  test('erklärt, warum kein Menü gefunden wurde, statt eines zu erfinden', async ({ page }) => {
    await page.goto('/menu-generator')
    await page.getByLabel('Budget pro Person').fill('10')
    await page.getByRole('button', { name: /4 Gänge/ }).click()
    await page.getByRole('button', { name: 'Menü generieren' }).click()

    const alert = page.getByRole('alert').filter({ hasText: 'Das kannst du tun' })
    await expect(alert).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Dein Menü' })).toHaveCount(0)
  })
})
