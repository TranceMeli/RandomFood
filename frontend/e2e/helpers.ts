import { expect, type Page } from '@playwright/test'
import { DEMO_PASSWORD } from './api.ts'

export { DEMO_PASSWORD, login } from './api.ts'

/** Legt die ersten Gerichte des Restaurants in den Warenkorb, bis der Mindestbestellwert erreicht ist. */
export async function fillCartFromRestaurant(page: Page, restaurantName = 'Bella Italia', dishCount = 3) {
  await page.goto('/restaurants')
  await page.getByRole('link', { name: new RegExp(restaurantName) }).first().click()
  await expect(page.getByRole('heading', { level: 1, name: restaurantName })).toBeVisible()

  for (let i = 0; i < dishCount; i++) {
    await page.getByRole('button', { name: /auswählen$/ }).nth(i).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('button', { name: /^Hinzufügen/ }).click()
    await expect(dialog).toBeHidden()
  }
}

export async function fillDeliveryData(page: Page) {
  await page.getByLabel(/^Name/).fill('Erika Muster')
  await page.getByLabel(/^E-Mail/).fill('erika@example.com')
  await page.getByLabel(/^Telefon/).fill('0301234567')
  await page.getByLabel(/^Straße/).fill('Teststraße 1')
  await page.getByLabel(/^PLZ/).fill('10115')
  await page.getByLabel(/^Ort/).fill('Berlin')
}

/** Anmeldung über das Formular; nur dort verwenden, wo genau das getestet wird. Sonst `login` aus api.ts. */
export async function loginViaUi(page: Page, username: string) {
  await page.goto('/login')
  await page.getByLabel(/^Benutzername oder E-Mail/).fill(username)
  await page.getByLabel(/^Passwort/).fill(DEMO_PASSWORD)
  await page.getByRole('button', { name: 'Anmelden', exact: true }).last().click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'))
}
