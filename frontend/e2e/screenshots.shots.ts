import { expect, test, type Page } from '@playwright/test'
import { resolve } from 'node:path'

// Nimmt die Bilder für die README auf: `npm run screenshots` im Ordner frontend.
const OUT = resolve(import.meta.dirname, '../../docs/screenshots')
const shot = (page: Page, name: string) => page.screenshot({ path: `${OUT}/${name}.png` })

test.use({ locale: 'en-GB' })
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('randomfood.locale', 'en'))
})

async function addDishes(page: Page, count: number) {
  await page.goto('/restaurants/bella-italia')
  await expect(page.getByRole('heading', { level: 1, name: 'Bella Italia' })).toBeVisible()
  for (let i = 0; i < count; i++) {
    await page.getByRole('button', { name: /^Select / }).nth(i).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('button', { name: /^Add ·/ }).click()
    await expect(dialog).toBeHidden()
  }
}

test('Startseite', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Menu suggestions for you')).toBeVisible()
  await page.waitForTimeout(800)
  await shot(page, 'home')
})

test('Menügenerator', async ({ page }) => {
  await page.goto('/menu-generator')
  await page.getByRole('button', { name: /Italian/ }).click()
  await page.getByRole('button', { name: 'Generate menu' }).click()
  await expect(page.getByRole('heading', { name: 'Your menu' })).toBeVisible()
  await page.getByRole('button', { name: 'Main course', exact: false }).first().click().catch(() => {})
  await page.waitForTimeout(1500)
  await page.evaluate(() => window.scrollTo(0, 0))
  await shot(page, 'menu-generator')
})

test('Restaurant mit Warenkorb', async ({ page }) => {
  await addDishes(page, 1)
  await page.waitForTimeout(5000) // Hinweise „zum Warenkorb hinzugefügt“ ausblenden lassen
  await page.evaluate(() => window.scrollTo(0, 0))
  await shot(page, 'restaurant')
})

test('Bestellung und Dashboard', async ({ page, browser }) => {
  await addDishes(page, 3)
  await page.goto('/checkout')
  await page.getByLabel(/^Name/).fill('Erika Muster')
  await page.getByLabel(/^Email/).fill('erika@example.com')
  await page.getByLabel(/^Phone/).fill('0301234567')
  await page.getByLabel(/^Street/).fill('Example Street 1')
  await page.getByLabel(/^Postcode/).fill('10115')
  await page.getByLabel(/^City/).fill('Berlin')
  await page.getByRole('button', { name: 'Continue to time and payment' }).click()
  await page.getByRole('button', { name: 'Continue to review' }).click()
  await page.getByRole('button', { name: 'Place order' }).click()
  await expect(page.getByRole('heading', { name: 'Thank you for your order!' })).toBeVisible()
  await page.waitForTimeout(600)
  await shot(page, 'order-tracking')

  const owner = await (await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: 'en-GB' })).newPage()
  await owner.addInitScript(() => localStorage.setItem('randomfood.locale', 'en'))
  await owner.goto('/login')
  await owner.getByLabel(/^Username or email/).fill('demo-restaurant')
  await owner.getByLabel(/^Password/).fill('demo-pass-1234')
  await owner.getByRole('button', { name: 'Sign in', exact: true }).last().click()
  await owner.waitForURL((url) => !url.pathname.startsWith('/login'))
  await owner.goto('/restaurant')
  await expect(owner.getByRole('heading', { name: 'Restaurant dashboard' })).toBeVisible()
  await expect(owner.getByText('Erika Muster').first()).toBeVisible()
  await owner.waitForTimeout(600)
  await shot(owner, 'dashboard')
})

test('Mobil', async ({ browser }) => {
  const context = await browser.newContext({ ...devices_pixel(), deviceScaleFactor: 2, locale: 'en-GB' })
  const page = await context.newPage()
  await page.addInitScript(() => localStorage.setItem('randomfood.locale', 'en'))
  await page.goto('/menu-generator')
  await page.getByRole('button', { name: 'Generate menu' }).click()
  await expect(page.getByRole('heading', { name: 'Your menu' })).toBeVisible()
  await page.waitForTimeout(1500)
  await page.getByRole('heading', { name: 'Your menu' }).scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollBy(0, -150)) // unter die fixierte Kopfzeile
  await shot(page, 'mobile')
  await context.close()
})

import { devices } from '@playwright/test'
function devices_pixel() {
  return devices['Pixel 7']
}
