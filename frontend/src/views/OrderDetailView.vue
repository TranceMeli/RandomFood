<script setup lang="ts">
import { intlLocale, t } from '@/i18n'
import { Check, CircleCheck, CircleX, Copy, Phone, RotateCw } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import AlertMessage from '@/components/common/AlertMessage.vue'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import OrderIssuePanel from '@/components/orders/OrderIssuePanel.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { useConfirm } from '@/composables/useConfirm'
import { useReorder } from '@/composables/useReorder'
import { useToast } from '@/composables/useToast'
import { guestOrders } from '@/services/guestOrders'
import { useAuthStore } from '@/stores/auth'
import { useOrdersStore } from '@/stores/orders'
import type { Order, OrderStatus } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { formatPrice } from '@/utils/format'
import { COURSE_LABELS, ORDER_STATUS_LABELS, PAYMENT_LABELS } from '@/utils/labels'

// Aktualisiert den Status ohne WebSockets; 15 s reichen für Bestellzustände, die sich im Minutentakt ändern.
const POLL_MS = 15_000
const STEPS: OrderStatus[] = ['pending', 'confirmed', 'preparing', 'ready', 'on_the_way', 'delivered']
const PAYMENT_STATUS_LABELS = { pending: 'Offen', paid: 'Bezahlt', failed: 'Fehlgeschlagen', refunded: 'Erstattet', void: 'Hinfällig' } as const

const route = useRoute()
const orders = useOrdersStore()
const auth = useAuthStore()
const { show } = useToast()
const { confirm } = useConfirm()
const { reorder } = useReorder()

const order = ref<Order | null>(null)
const notFound = ref(false)
const loadError = ref('')
const busy = ref(false)
let timer: ReturnType<typeof setInterval> | undefined
// Aktuelle Zeit für die Restzeit; minütlich genug, die Anzeige soll nicht flackern.
const now = ref(Date.now())
let clock: ReturnType<typeof setInterval> | undefined

const reference = computed(() => String(route.params.reference))
// Gäste öffnen die Bestellung über einen Link mit Schlüssel (?token=…); sonst der im Browser gemerkte.
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : guestOrders.tokenFor(reference.value)))
const isFinal = computed(() => order.value?.status === 'delivered' || order.value?.status === 'cancelled')
const reached = computed(() => new Set(order.value?.history.map((h) => h.status)))
const canCancel = computed(() => order.value?.allowedNext.includes('cancelled') ?? false)
const shareUrl = computed(() => (token.value ? `${window.location.origin}/orders/${reference.value}?token=${token.value}` : ''))

const clockTime = (iso: string) => new Date(iso).toLocaleTimeString(intlLocale.value, { hour: '2-digit', minute: '2-digit' })
/** Zeitpunkt, an dem die Bestellung den Schritt erreicht hat (aus dem Verlauf), sonst leer. */
const timeOf = (status: OrderStatus) => {
  const entry = order.value?.history.find((h) => h.status === status)
  return entry ? clockTime(entry.createdAt) : ''
}
/** Restzeit bis zur voraussichtlichen Ankunft; nur bei Sofortbestellungen, nie negativ. */
const minutesLeft = computed(() => {
  const o = order.value
  if (!o || isFinal.value || o.scheduledFor) return null
  return Math.max(1, Math.ceil((new Date(o.estimatedArrival).getTime() - now.value) / 60_000))
})

const fmt = (iso: string) => new Date(iso).toLocaleString(intlLocale.value, { weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
const arrival = computed(() => {
  const o = order.value
  if (!o || isFinal.value) return ''
  return o.scheduledFor
    ? t('Wunschzeit: {time} Uhr', { time: fmt(o.scheduledFor) })
    : t('Voraussichtlich bis {time} Uhr', { time: new Date(o.estimatedArrival).toLocaleTimeString(intlLocale.value, { hour: '2-digit', minute: '2-digit' }) })
})

async function refresh() {
  try {
    order.value = await orders.load(reference.value, token.value)
    loadError.value = ''
    notFound.value = false
  } catch (e) {
    const status = (e as { response?: { status?: number } }).response?.status
    if (status === 404) notFound.value = true
    else loadError.value = apiErrorMessage(e)
  }
}

async function cancel() {
  if (!order.value) return
  const ok = await confirm({
    title: t('Bestellung stornieren?'),
    message: t('Die Bestellung wird storniert. Eine geleistete Zahlung wird erstattet.'),
    confirmLabel: t('Bestellung stornieren'),
    danger: true,
  })
  if (!ok) return
  busy.value = true
  try {
    order.value = await orders.changeStatus(order.value.id, 'cancelled', token.value)
    show(t('Bestellung storniert'))
  } catch (e) {
    show(apiErrorMessage(e))
  } finally {
    busy.value = false
  }
}

async function claim() {
  if (!order.value) return
  busy.value = true
  try {
    order.value = await orders.claim(order.value.id, token.value)
    show(t('Die Bestellung gehört jetzt zu deinem Konto'))
  } catch (e) {
    show(apiErrorMessage(e))
  } finally {
    busy.value = false
  }
}

async function copyLink() {
  try {
    await navigator.clipboard.writeText(shareUrl.value)
    show(t('Link kopiert'))
  } catch {
    show(t('Der Link konnte nicht kopiert werden.'))
  }
}

onMounted(async () => {
  // Direkt nach dem Bestellen ist die Bestellung schon im Store; trotzdem frisch vom Server laden.
  if (orders.current?.id === reference.value) order.value = orders.current
  await refresh()
  timer = setInterval(() => {
    if (!isFinal.value) refresh()
  }, POLL_MS)
  clock = setInterval(() => (now.value = Date.now()), 30_000)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  clearInterval(clock)
})
watch(reference, refresh)
</script>

<template>
  <EmptyState
    v-if="notFound"
    page
    :title="$t('Bestellung nicht gefunden')"
    :text="$t('Diese Bestellung gibt es nicht, oder der Link ist unvollständig. Gast-Bestellungen öffnest du mit dem Link aus deiner Bestätigung.')"
  >
    <AppButton to="/restaurants">{{ $t('Restaurants ansehen') }}</AppButton>
  </EmptyState>
  <AlertMessage v-else-if="loadError && !order" variant="danger">{{ loadError }}</AlertMessage>
  <LoadingBlock v-else-if="!order" :label="$t('Lade Bestellung …')" />

  <div v-else class="mx-auto max-w-2xl space-y-6">
    <header class="text-center">
      <CircleX v-if="order.status === 'cancelled'" class="mx-auto size-14 text-danger" aria-hidden="true" />
      <CircleCheck v-else class="mx-auto size-14 text-success" aria-hidden="true" />
      <h1 class="mt-2 text-2xl font-bold text-secondary">
        {{ order.status === 'cancelled' ? $t('Bestellung storniert') : order.status === 'delivered' ? $t('Guten Appetit!') : $t('Danke für deine Bestellung!') }}
      </h1>
      <p class="text-text-secondary">{{ $t('Bestellnummer') }} <strong data-testid="order-reference">{{ order.id }}</strong> {{ $t('bei {restaurantName}', { restaurantName: order.restaurantName }) }}</p>
      <p class="mt-1 text-xs text-text-secondary">{{ $t('Prototyp: Diese Bestellung ist simuliert und wird nicht zubereitet.') }}</p>
    </header>

    <section class="rounded-2xl border border-border bg-surface p-5 shadow-card" aria-labelledby="status-heading">
      <div class="mb-3 flex items-center justify-between gap-2">
        <h2 id="status-heading" class="font-bold text-secondary">{{ $t('Bestellstatus') }}</h2>
        <StatusBadge :status="order.status" data-testid="order-status" />
      </div>
      <div v-if="arrival" class="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <p class="text-lg font-semibold text-text-primary" data-testid="order-arrival">{{ arrival }}</p>
        <p v-if="minutesLeft !== null" class="text-2xl font-bold text-secondary" data-testid="order-minutes-left">
          {{ $t('noch ca. {n} Min.', { n: minutesLeft }) }}
        </p>
      </div>
      <ol v-if="order.status !== 'cancelled'" class="flex flex-col gap-3 sm:flex-row sm:gap-0">
        <li
          v-for="(s, i) in STEPS"
          :key="s"
          class="relative flex items-center gap-3 text-sm sm:flex-1 sm:flex-col sm:gap-1 sm:text-center"
          :class="s === order.status ? 'font-bold text-cta' : reached.has(s) ? 'text-text-primary' : 'text-text-secondary'"
          :aria-current="s === order.status ? 'step' : undefined"
        >
          <span
            v-if="i > 0"
            class="absolute right-1/2 top-3 hidden h-0.5 w-full sm:block"
            :class="reached.has(s) ? 'bg-success' : 'bg-border-strong/40'"
            aria-hidden="true"
          />
          <span
            class="relative z-10 grid size-6 shrink-0 place-items-center rounded-full text-white"
            :class="s === order.status ? 'bg-cta' : reached.has(s) ? 'bg-success' : 'bg-border-strong/40'"
            aria-hidden="true"
          >
            <Check v-if="reached.has(s) && s !== order.status" class="size-3.5" />
            <span v-else-if="s === order.status" class="size-2 rounded-full bg-white" />
          </span>
          <span>
            {{ $t(ORDER_STATUS_LABELS[s]) }}
            <span v-if="s === order.status" class="sr-only">({{ $t('aktuell') }})</span>
            <span v-if="timeOf(s)" class="block text-xs font-normal text-text-secondary">{{ timeOf(s) }}</span>
          </span>
        </li>
      </ol>
      <p v-else class="text-sm text-text-secondary">{{ $t('Diese Bestellung wurde storniert. Eine bereits geleistete Zahlung wird erstattet.') }}</p>
      <p v-if="!isFinal" class="mt-3 text-xs text-text-secondary">{{ $t('Der Status wird automatisch alle 15 Sekunden aktualisiert.') }}</p>

      <div class="mt-4 flex flex-wrap gap-2">
        <AppButton v-if="canCancel" variant="outline" size="sm" :disabled="busy" @click="cancel">{{ $t('Bestellung stornieren') }}</AppButton>
        <a
          v-if="order.restaurantPhone && !isFinal"
          :href="`tel:${order.restaurantPhone.replace(/\s/g, '')}`"
          class="inline-flex items-center justify-center gap-2 rounded-full border border-border-strong bg-surface px-4 py-2 text-sm font-semibold text-text-primary hover:bg-surface-2"
        >
          <Phone class="size-4" aria-hidden="true" /> {{ $t('Restaurant anrufen') }}
        </a>
        <AppButton variant="secondary" size="sm" @click="reorder(order)"><RotateCw class="size-4" aria-hidden="true" /> {{ $t('Nochmal bestellen') }}</AppButton>
      </div>
    </section>

    <OrderIssuePanel :order="order" :token="token" @updated="order = $event" />

    <section v-if="order.guest" class="space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card" aria-labelledby="guest-heading">
      <h2 id="guest-heading" class="font-bold text-secondary">{{ $t('Du hast als Gast bestellt') }}</h2>
      <p class="text-sm text-text-secondary">{{ $t('Speichere diesen Link, um den Status später wieder zu öffnen. Wer den Link kennt, sieht die Bestellung.') }}</p>
      <div class="flex flex-wrap gap-2">
        <AppButton variant="outline" size="sm" @click="copyLink"><Copy class="size-4" aria-hidden="true" /> {{ $t('Link kopieren') }}</AppButton>
        <AppButton v-if="auth.isLoggedIn" size="sm" :disabled="busy" @click="claim">{{ $t('Meinem Konto zuordnen') }}</AppButton>
        <AppButton v-else size="sm" :to="`/login?mode=register&claim=${order.id}`">{{ $t('Konto erstellen und Bestellung speichern') }}</AppButton>
      </div>
      <p v-if="!auth.isLoggedIn" class="text-sm text-text-secondary">
        {{ $t('Schon ein Konto?') }}
        <RouterLink :to="`/login?claim=${order.id}`" class="font-semibold text-cta underline hover:text-cta-hover">{{ $t('Anmelden') }}</RouterLink>
      </p>
    </section>

    <section class="rounded-2xl border border-border bg-surface p-5 shadow-card">
      <h2 class="mb-3 font-bold text-secondary">{{ $t('Deine Bestellung') }}</h2>
      <ul class="space-y-3 text-sm">
        <li v-for="i in order.items" :key="i.id">
          <div class="flex justify-between gap-3"><span>{{ i.quantity }}× {{ $tc(i.name) }}</span><span>{{ formatPrice(i.lineTotal) }}</span></div>
          <ul v-if="i.components.length" class="text-text-secondary">
            <li v-for="c in i.components" :key="c.course">{{ $t(COURSE_LABELS[c.course]) }}: {{ $tc(c.name) }}<span v-if="c.choice"> ({{ $tc(c.choice) }})</span></li>
          </ul>
          <p v-if="i.options.length" class="text-text-secondary">{{ i.options.map((o) => $tc(o.name)).join(', ') }}</p>
          <p v-if="i.note" class="text-text-secondary">{{ $t('Anmerkung: „{note}“', { note: i.note }) }}</p>
        </li>
      </ul>
      <dl class="mt-3 space-y-1 border-t border-divider pt-3 text-sm">
        <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Zwischensumme') }}</dt><dd>{{ formatPrice(order.subtotal) }}</dd></div>
        <div class="flex justify-between"><dt class="text-text-secondary">{{ $t('Lieferkosten') }}</dt><dd>{{ order.deliveryFee === 0 ? $t('Gratis') : formatPrice(order.deliveryFee) }}</dd></div>
        <div v-if="order.tip > 0" class="flex justify-between"><dt class="text-text-secondary">{{ $t('Trinkgeld') }}</dt><dd>{{ formatPrice(order.tip) }}</dd></div>
        <div class="flex justify-between text-base font-bold text-secondary"><dt>{{ $t('Gesamt') }}</dt><dd data-testid="order-total">{{ formatPrice(order.total) }}</dd></div>
      </dl>
      <p class="mt-4 text-sm text-text-secondary">
        {{ order.delivery.name }}, {{ order.delivery.street }}, {{ order.delivery.zipCode }} {{ order.delivery.city }}<br />
        {{ $t(PAYMENT_LABELS[order.payment.method]) }} · {{ $t(PAYMENT_STATUS_LABELS[order.payment.status]) }}
      </p>
    </section>

    <div class="text-center"><AppButton to="/" variant="outline">{{ $t('Zur Startseite') }}</AppButton></div>
  </div>
</template>
