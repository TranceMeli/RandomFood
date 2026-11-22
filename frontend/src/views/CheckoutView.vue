<script setup lang="ts">
import { intlLocale, locale, t } from '@/i18n'
import { translateServerMessage } from '@/i18n/serverMessages'
import { Check, CircleAlert } from '@lucide/vue'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AlertMessage from '@/components/common/AlertMessage.vue'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'
import { createAddress, listAddresses, type SavedAddress } from '@/services/addressApi'
import { useAuthStore } from '@/stores/auth'
import { useCartStore } from '@/stores/cart'
import { useDeliveryAddressStore } from '@/stores/deliveryAddress'
import { useOrdersStore } from '@/stores/orders'
import type { DeliveryDetails, PaymentMethod } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { formatPrice } from '@/utils/format'
import { PAYMENT_LABELS } from '@/utils/labels'
import { dayOptions, slotsFor, toIso } from '@/utils/schedule'

const cart = useCartStore()
const orders = useOrdersStore()
const auth = useAuthStore()
const addressStore = useDeliveryAddressStore()
const router = useRouter()
const { show } = useToast()

const STEPS = ['Adresse und Kontakt', 'Zeit und Zahlung', 'Prüfen und bestellen'] as const
const step = ref(1)

const form = reactive({
  name: [auth.user?.first_name, auth.user?.last_name].filter(Boolean).join(' '),
  email: auth.user?.email ?? '',
  phone: auth.user?.phone ?? '',
  street: addressStore.address?.street ?? '',
  zip: addressStore.address?.zip ?? '',
  city: addressStore.address?.city ?? '',
  note: '',
  payment: 'card' as PaymentMethod,
})
const errors = ref<Partial<Record<keyof typeof form, string>>>({})
const submitting = ref(false)
const submitError = ref('')
const savedAddresses = ref<SavedAddress[]>([])
const saveAddress = ref(false)

// Ein Schlüssel pro Bestellversuch: Doppelklick oder Wiederholung erzeugt keine zweite Bestellung.
const idempotencyKey = crypto.randomUUID()

const restaurant = computed(() => cart.restaurant)
const mode = ref<'asap' | 'later'>('asap')
const days = computed(() => (restaurant.value ? dayOptions(restaurant.value) : []))
const day = ref('')
const time = ref('')
const times = computed(() => {
  const chosen = days.value.find((d) => d.value === day.value)
  return chosen && restaurant.value ? slotsFor(chosen.date, restaurant.value) : []
})
const closed = computed(() => cart.quote?.isOpen === false)

watch([mode, day, time], () => {
  if (mode.value === 'asap') cart.scheduledFor = null
  else cart.scheduledFor = day.value && time.value ? toIso(day.value, time.value) : null
})
watch(day, () => {
  if (!times.value.includes(time.value)) time.value = times.value[0] ?? ''
})
// Geschlossenes Restaurant: ohne Wunschzeit ist keine Bestellung möglich, daher gleich „später“ vorwählen.
watch(closed, (isClosed) => {
  if (isClosed) startLater()
})

function startLater() {
  mode.value = 'later'
  day.value ||= days.value[0]?.value ?? ''
  time.value ||= times.value[0] ?? ''
}

// Feste Auswahl in Euro; das Backend begrenzt das Trinkgeld auf 0–50 €.
const TIPS = [0, 1, 2, 3]

function useAddress(id: string) {
  const a = savedAddresses.value.find((x) => String(x.id) === id)
  if (!a) return
  form.street = a.street
  form.zip = a.zipCode
  form.city = a.city
  saveAddress.value = false
}

onMounted(async () => {
  await cart.refreshQuote()
  if (cart.quote?.isOpen === false) startLater()
  if (auth.isLoggedIn) {
    try {
      savedAddresses.value = await listAddresses()
      const preferred = savedAddresses.value.find((a) => a.isDefault) ?? savedAddresses.value[0]
      if (preferred && !form.street) useAddress(String(preferred.id))
    } catch {
      // Gespeicherte Adressen sind optional.
    }
  }
})

function validateContact(): boolean {
  const e: typeof errors.value = {}
  if (!form.name.trim()) e.name = t('Bitte gib deinen Namen an.')
  if (!/^\S+@\S+\.\S+$/.test(form.email)) e.email = t('Bitte gib eine gültige E-Mail-Adresse an, z. B. name@beispiel.de.')
  if (form.phone.replace(/\D/g, '').length < 6) e.phone = t('Bitte gib eine Telefonnummer für Rückfragen an.')
  if (!form.street.trim()) e.street = t('Bitte gib Straße und Hausnummer an.')
  if (!/^\d{5}$/.test(form.zip)) e.zip = t('Die PLZ hat 5 Ziffern, z. B. 10115.')
  if (!form.city.trim()) e.city = t('Bitte gib deinen Ort an.')
  errors.value = e
  return Object.keys(e).length === 0
}

const scheduleProblem = computed(() => {
  if (mode.value === 'later' && (!day.value || !time.value)) return t('Bitte wähle Tag und Uhrzeit für deine Wunschzeit.')
  return translateServerMessage(cart.quote?.scheduleError ?? '')
})

async function next() {
  if (step.value === 1 && !validateContact()) return
  if (step.value === 2 && scheduleProblem.value) return
  step.value++
  window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}

const back = () => step.value--

async function submit() {
  if (submitting.value) return
  submitError.value = ''
  if (!cart.canCheckout) return
  submitting.value = true
  try {
    const details: DeliveryDetails = { ...form, tip: cart.tip, scheduledFor: cart.scheduledFor }
    const order = await orders.placeOrder(details, idempotencyKey)
    addressStore.set({ street: form.street, zip: form.zip, city: form.city })
    if (saveAddress.value && auth.isLoggedIn) {
      createAddress({ street: form.street, zipCode: form.zip, city: form.city }).catch(() => show('Adresse konnte nicht gespeichert werden.'))
    }
    await router.push({ path: `/orders/${order.id}`, query: order.guest && order.accessToken ? { token: order.accessToken } : {} })
  } catch (err) {
    submitError.value = apiErrorMessage(err, { fallback: 'Die Bestellung konnte nicht aufgegeben werden.' })
    await cart.refreshQuote() // z. B. nach „nicht mehr verfügbar“ aktuelle Preise und Hinweise holen
  } finally {
    submitting.value = false
  }
}

const input = 'w-full rounded-xl border bg-background px-3.5 py-2.5 text-base outline-none focus:border-cta'
const payments = Object.keys(PAYMENT_LABELS) as PaymentMethod[]
const scheduledLabel = computed(() =>
  cart.scheduledFor
    ? new Date(cart.scheduledFor).toLocaleString(intlLocale.value, { weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) + (locale.value === 'de' ? ' Uhr' : '')
    : '',
)
</script>

<template>
  <EmptyState v-if="cart.isEmpty" page :title="$t('Nichts zu bestellen')" :text="$t('Dein Warenkorb ist leer.')">
    <AppButton to="/restaurants">{{ $t('Restaurants ansehen') }}</AppButton>
  </EmptyState>

  <div v-else class="space-y-6">
    <div>
      <h1 class="text-2xl font-bold text-secondary">{{ $t('Kasse') }}</h1>
      <ol class="mt-3 flex flex-wrap gap-2 text-sm font-semibold" :aria-label="$t('Schritte der Bestellung')">
        <li
          v-for="(label, i) in STEPS"
          :key="label"
          :aria-current="step === i + 1 ? 'step' : undefined"
          class="inline-flex items-center gap-1.5 rounded-full px-3 py-1"
          :class="step === i + 1 ? 'bg-cta text-white' : step > i + 1 ? 'bg-success/10 text-success' : 'bg-surface-2 text-text-secondary'"
        >
          <Check v-if="step > i + 1" class="size-4" aria-hidden="true" />
          <span v-else aria-hidden="true">{{ i + 1 }}</span>
          {{ $t(label) }}
        </li>
      </ol>
    </div>

    <div class="grid items-start gap-6 lg:grid-cols-[1fr_22rem]">
      <form class="space-y-6" novalidate @submit.prevent="step < 3 ? next() : submit()">
        <template v-if="step === 1">
          <AlertMessage v-if="!auth.isLoggedIn" variant="info">
            {{ $t('Du bestellst als Gast, ein Konto brauchst du nicht.') }}
            <RouterLink :to="{ path: '/login', query: { redirect: '/checkout' } }" class="font-semibold underline">{{ $t('Anmelden, um Adressen und Bestellungen zu speichern.') }}</RouterLink>
          </AlertMessage>

          <fieldset class="space-y-4 rounded-2xl border border-border bg-surface p-5 shadow-card">
            <legend class="px-1 font-bold text-secondary">{{ $t('Lieferadresse und Kontakt') }}</legend>
            <p class="text-sm text-text-secondary"><span class="text-danger" aria-hidden="true">*</span> {{ $t('Pflichtfeld') }}</p>

            <div v-if="savedAddresses.length">
              <label for="saved-address" class="mb-1 block text-sm font-medium">{{ $t('Gespeicherte Adresse') }}</label>
              <select id="saved-address" :class="[input, 'border-border-strong']" @change="useAddress(($event.target as HTMLSelectElement).value)">
                <option v-for="a in savedAddresses" :key="a.id" :value="a.id">
                  {{ a.label ? `${a.label}: ` : '' }}{{ a.street }}, {{ a.zipCode }} {{ a.city }}
                </option>
              </select>
            </div>

            <div class="grid gap-4 sm:grid-cols-2">
              <div class="sm:col-span-2">
                <label for="name" class="mb-1 block text-sm font-medium">{{ $t('Name') }}<span class="text-danger" aria-hidden="true"> *</span></label>
                <input id="name" v-model="form.name" autocomplete="name" :class="[input, errors.name ? 'border-danger' : 'border-border-strong']" :aria-invalid="!!errors.name" :aria-describedby="errors.name ? 'name-err' : undefined" />
                <p v-if="errors.name" id="name-err" class="mt-1 flex items-start gap-1 text-sm text-danger"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ errors.name }}</p>
              </div>
              <div>
                <label for="email" class="mb-1 block text-sm font-medium">{{ $t('E-Mail') }}<span class="text-danger" aria-hidden="true"> *</span></label>
                <input id="email" v-model="form.email" type="email" autocomplete="email" :class="[input, errors.email ? 'border-danger' : 'border-border-strong']" :aria-invalid="!!errors.email" :aria-describedby="errors.email ? 'email-err' : undefined" />
                <p v-if="errors.email" id="email-err" class="mt-1 flex items-start gap-1 text-sm text-danger"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ errors.email }}</p>
              </div>
              <div>
                <label for="phone" class="mb-1 block text-sm font-medium">{{ $t('Telefon') }}<span class="text-danger" aria-hidden="true"> *</span></label>
                <input id="phone" v-model="form.phone" type="tel" autocomplete="tel" :class="[input, errors.phone ? 'border-danger' : 'border-border-strong']" :aria-invalid="!!errors.phone" :aria-describedby="errors.phone ? 'phone-err' : undefined" />
                <p v-if="errors.phone" id="phone-err" class="mt-1 flex items-start gap-1 text-sm text-danger"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ errors.phone }}</p>
              </div>
              <div class="sm:col-span-2">
                <label for="street" class="mb-1 block text-sm font-medium">{{ $t('Straße und Hausnummer') }}<span class="text-danger" aria-hidden="true"> *</span></label>
                <input id="street" v-model="form.street" autocomplete="street-address" :class="[input, errors.street ? 'border-danger' : 'border-border-strong']" :aria-invalid="!!errors.street" :aria-describedby="errors.street ? 'street-err' : undefined" />
                <p v-if="errors.street" id="street-err" class="mt-1 flex items-start gap-1 text-sm text-danger"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ errors.street }}</p>
              </div>
              <div>
                <label for="zip" class="mb-1 block text-sm font-medium">{{ $t('PLZ') }}<span class="text-danger" aria-hidden="true"> *</span></label>
                <input id="zip" v-model="form.zip" inputmode="numeric" maxlength="5" autocomplete="postal-code" :class="[input, errors.zip ? 'border-danger' : 'border-border-strong']" :aria-invalid="!!errors.zip" :aria-describedby="errors.zip ? 'zip-err' : undefined" />
                <p v-if="errors.zip" id="zip-err" class="mt-1 flex items-start gap-1 text-sm text-danger"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ errors.zip }}</p>
              </div>
              <div>
                <label for="city" class="mb-1 block text-sm font-medium">{{ $t('Ort') }}<span class="text-danger" aria-hidden="true"> *</span></label>
                <input id="city" v-model="form.city" autocomplete="address-level2" :class="[input, errors.city ? 'border-danger' : 'border-border-strong']" :aria-invalid="!!errors.city" :aria-describedby="errors.city ? 'city-err' : undefined" />
                <p v-if="errors.city" id="city-err" class="mt-1 flex items-start gap-1 text-sm text-danger"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /> {{ errors.city }}</p>
              </div>
              <div class="sm:col-span-2">
                <label for="note" class="mb-1 block text-sm font-medium">{{ $t('Lieferhinweise (optional)') }}</label>
                <textarea id="note" v-model="form.note" rows="2" maxlength="300" :class="[input, 'border-border-strong']" :placeholder="$t('z. B. Bitte im 3. Stock klingeln')" />
              </div>
              <label v-if="auth.isLoggedIn" class="flex items-center gap-2 text-sm sm:col-span-2">
                <input v-model="saveAddress" type="checkbox" class="size-4 accent-primary" /> {{ $t('Diese Adresse für spätere Bestellungen speichern') }}
              </label>
            </div>
          </fieldset>
        </template>

        <template v-else-if="step === 2">
          <fieldset class="space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card">
            <legend class="px-1 font-bold text-secondary">{{ $t('Lieferzeit') }}</legend>
            <AlertMessage v-if="closed" variant="warning">
              {{ $t('{name} hat gerade geschlossen', { name: restaurant?.name }) }}<template v-if="cart.quote?.nextOpen"> ({{ translateServerMessage(cart.quote.nextOpen) }})</template>. {{ $t('Wähle eine Wunschzeit, wir liefern dann zur gewählten Zeit.') }}
            </AlertMessage>
            <div class="grid gap-2 sm:grid-cols-2">
              <label class="flex min-h-11 cursor-pointer items-start gap-3 rounded-xl border border-border-strong px-4 py-3 has-[:checked]:border-cta has-[:checked]:bg-primary-light has-[:disabled]:opacity-60">
                <input v-model="mode" type="radio" value="asap" class="mt-1 size-5 accent-primary" :disabled="closed" />
                <span><span class="block font-semibold">{{ $t('So schnell wie möglich') }}</span><span class="text-sm text-text-secondary">{{ $t('{etaMin}–{etaMax} Minuten', { etaMin: restaurant?.etaMin, etaMax: restaurant?.etaMax }) }}</span></span>
              </label>
              <label class="flex min-h-11 cursor-pointer items-start gap-3 rounded-xl border border-border-strong px-4 py-3 has-[:checked]:border-cta has-[:checked]:bg-primary-light">
                <input v-model="mode" type="radio" value="later" class="mt-1 size-5 accent-primary" @change="startLater" />
                <span><span class="block font-semibold">{{ $t('Wunschzeit') }}</span><span class="text-sm text-text-secondary">{{ $t('Bis zu 7 Tage im Voraus') }}</span></span>
              </label>
            </div>
            <div v-if="mode === 'later'" class="grid gap-3 sm:grid-cols-2">
              <div>
                <label for="day" class="mb-1 block text-sm font-medium">{{ $t('Tag') }}</label>
                <select id="day" v-model="day" :class="[input, 'border-border-strong']">
                  <option v-for="d in days" :key="d.value" :value="d.value">{{ d.label }}</option>
                </select>
              </div>
              <div>
                <label for="time" class="mb-1 block text-sm font-medium">{{ $t('Uhrzeit') }}</label>
                <select id="time" v-model="time" :class="[input, 'border-border-strong']">
                  <option v-for="slot in times" :key="slot" :value="slot">{{ slot }}</option>
                </select>
              </div>
            </div>
            <AlertMessage v-if="scheduleProblem" variant="danger">{{ scheduleProblem }}</AlertMessage>
          </fieldset>

          <fieldset class="rounded-2xl border border-border bg-surface p-5 shadow-card">
            <legend class="px-1 font-bold text-secondary">{{ $t('Zahlungsart') }}</legend>
            <div class="mt-2 space-y-2">
              <label v-for="p in payments" :key="p" class="flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border border-border-strong px-4 py-2.5 has-[:checked]:border-cta has-[:checked]:bg-primary-light">
                <input v-model="form.payment" type="radio" name="payment" :value="p" class="size-5 accent-primary" /> {{ $t(PAYMENT_LABELS[p]) }}
              </label>
            </div>
            <p class="mt-3 text-sm text-text-secondary">{{ $t('Prototyp: Es werden keine echten Zahlungen abgewickelt und keine Zahlungsdaten abgefragt.') }}</p>
          </fieldset>

          <fieldset class="rounded-2xl border border-border bg-surface p-5 shadow-card">
            <legend class="px-1 font-bold text-secondary">{{ $t('Trinkgeld für die Lieferung') }}</legend>
            <div class="mt-2 flex flex-wrap gap-2">
              <label v-for="tip in TIPS" :key="tip" class="inline-flex min-h-11 cursor-pointer items-center rounded-full border border-border-strong px-5 text-sm font-semibold has-[:checked]:border-cta has-[:checked]:bg-primary-light has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2">
                <input v-model="cart.tip" type="radio" name="tip" :value="tip" class="sr-only" />
                {{ tip === 0 ? $t('Kein Trinkgeld') : formatPrice(tip) }}
              </label>
            </div>
            <p class="mt-2 text-sm text-text-secondary">{{ $t('Freiwillig. Das Trinkgeld wird zur Gesamtsumme addiert.') }}</p>
          </fieldset>
        </template>

        <template v-else>
          <section class="space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card" aria-labelledby="review-heading">
            <h2 id="review-heading" class="font-bold text-secondary">{{ $t('Bitte prüfe deine Bestellung') }}</h2>
            <dl class="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[auto_1fr]">
              <dt class="font-semibold text-secondary">{{ $t('Lieferung an') }}</dt>
              <dd>{{ form.name }}, {{ form.street }}, {{ form.zip }} {{ form.city }}<br />{{ form.phone }} · {{ form.email }}<span v-if="form.note"><br />{{ $t('Hinweis: „{note}“', { note: form.note }) }}</span></dd>
              <dt class="font-semibold text-secondary">{{ $t('Lieferzeit') }}</dt>
              <dd>{{ cart.scheduledFor ? $t('Wunschzeit: {scheduledLabel}', { scheduledLabel: scheduledLabel }) : $t('So schnell wie möglich ({etaMin}–{etaMax} Min.)', { etaMin: restaurant?.etaMin, etaMax: restaurant?.etaMax }) }}</dd>
              <dt class="font-semibold text-secondary">{{ $t('Zahlung') }}</dt>
              <dd>{{ $t(PAYMENT_LABELS[form.payment]) }}</dd>
            </dl>
            <ul class="divide-y divide-divider border-t border-divider text-sm">
              <li v-for="l in cart.lines" :key="l.key" class="flex justify-between gap-3 py-2" :class="cart.unavailableKeys.has(l.key) ? 'text-danger' : ''">
                <span>
                  {{ l.quantity }}× {{ $tc(l.name) }}<span v-if="cart.unavailableKeys.has(l.key)"> {{ $t('(nicht verfügbar)') }}</span>
                  <span v-if="l.optionNames.length || l.note" class="block text-text-secondary">{{ [...l.optionNames, l.note && `„${l.note}“`].filter(Boolean).join(', ') }}</span>
                </span>
                <span class="shrink-0">{{ formatPrice(l.unitPrice * l.quantity) }}</span>
              </li>
            </ul>
          </section>

          <div class="space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card">
            <dl class="space-y-1.5 text-sm">
              <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Zwischensumme') }}</dt><dd>{{ formatPrice(cart.pricing.subtotal) }}</dd></div>
              <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Lieferkosten') }}</dt><dd>{{ cart.pricing.deliveryFee === 0 ? $t('Gratis') : formatPrice(cart.pricing.deliveryFee) }}</dd></div>
              <div v-if="cart.pricing.tip > 0" class="flex justify-between"><dt class="text-text-secondary">{{ $t('Trinkgeld') }}</dt><dd>{{ formatPrice(cart.pricing.tip) }}</dd></div>
              <div class="flex justify-between border-t border-divider pt-2 text-xl font-bold text-secondary"><dt>{{ $t('Gesamt') }}</dt><dd data-testid="checkout-total">{{ formatPrice(cart.pricing.total) }}</dd></div>
            </dl>
            <AlertMessage v-if="cart.pricing.missingForMinOrder > 0" variant="warning">{{ $t('Mindestbestellwert noch nicht erreicht (es fehlen {missingForMinOrder}).', { missingForMinOrder: formatPrice(cart.pricing.missingForMinOrder) }) }}</AlertMessage>
            <AlertMessage v-if="cart.unavailableKeys.size" variant="danger">{{ $t('Einige Artikel sind nicht mehr verfügbar. Bitte entferne sie im Warenkorb.') }}</AlertMessage>
            <AlertMessage v-if="cart.quoteError" variant="danger">{{ cart.quoteError }}</AlertMessage>
            <AlertMessage v-if="submitError" variant="danger">{{ submitError }}</AlertMessage>
            <AppButton type="submit" size="lg" class="w-full" :disabled="submitting || !cart.canCheckout">
              {{ submitting ? $t('Zahlung wird simuliert …') : $t('Bestellung abschließen') }}
            </AppButton>
            <p class="text-center text-sm text-text-secondary">{{ $t('Du kannst die Bestellung stornieren, solange das Restaurant sie noch nicht bestätigt hat.') }}</p>
          </div>
        </template>

        <div class="flex flex-wrap gap-2">
          <AppButton v-if="step > 1" variant="outline" @click="back">{{ $t('Zurück') }}</AppButton>
          <AppButton v-if="step < 3" type="submit">{{ step === 1 ? $t('Weiter zu Zeit und Zahlung') : $t('Weiter zur Prüfung') }}</AppButton>
        </div>
      </form>

      <aside class="rounded-2xl border border-border bg-surface p-5 shadow-card lg:sticky lg:top-24" aria-labelledby="summary-heading">
        <h2 id="summary-heading" class="font-bold text-secondary">{{ $t('Deine Bestellung') }}</h2>
        <p class="text-sm text-text-secondary">{{ cart.restaurant?.name }}</p>
        <ul class="mt-3 space-y-1.5 text-sm">
          <li v-for="l in cart.lines" :key="l.key" class="flex justify-between gap-3">
            <span>{{ l.quantity }}× {{ $tc(l.name) }}</span>
            <span class="shrink-0">{{ formatPrice(l.unitPrice * l.quantity) }}</span>
          </li>
        </ul>
        <dl class="mt-3 space-y-1.5 border-t border-divider pt-3 text-sm">
          <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Zwischensumme') }}</dt><dd>{{ formatPrice(cart.pricing.subtotal) }}</dd></div>
          <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Lieferkosten') }}</dt><dd>{{ cart.pricing.deliveryFee === 0 ? $t('Gratis') : formatPrice(cart.pricing.deliveryFee) }}</dd></div>
          <div v-if="cart.pricing.tip > 0" class="flex justify-between"><dt class="text-text-secondary">{{ $t('Trinkgeld') }}</dt><dd>{{ formatPrice(cart.pricing.tip) }}</dd></div>
          <div class="flex justify-between pt-1 text-base font-bold text-secondary"><dt>{{ $t('Gesamt') }}</dt><dd>{{ formatPrice(cart.pricing.total) }}</dd></div>
        </dl>
        <p class="mt-2 text-xs text-text-secondary">{{ $t('Endgültige Preise berechnet der Server beim Bestellen.') }}</p>
      </aside>
    </div>
  </div>
</template>
