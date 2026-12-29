<script setup lang="ts">
import { intlLocale, t } from '@/i18n'
import { Clock, Volume2, VolumeX } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useReorder } from '@/composables/useReorder'
import { useToast } from '@/composables/useToast'
import { listOrders, setOrderStatus, type OrderScope } from '@/services/ordersApi'
import type { Order, OrderStatus } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { formatPrice } from '@/utils/format'
import { ORDER_STATUS_LABELS, STATUS_ACTION_LABELS } from '@/utils/labels'
import { chipClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import { useConfirm } from '@/composables/useConfirm'
import StatusBadge from '@/components/common/StatusBadge.vue'

const props = withDefaults(
  defineProps<{
    scope: OrderScope
    restaurant?: string
    /** Statusbuttons anzeigen (Restaurant/Admin). Ohne: nur Ansicht mit Link zur Detailseite. */
    manage?: boolean
    pollMs?: number
  }>(),
  { restaurant: undefined, manage: false, pollMs: 20_000 },
)

const { show } = useToast()
const { reorder } = useReorder()
const { confirm } = useConfirm()
const orders = ref<Order[]>([])
const status = ref<OrderStatus | ''>('')
const loading = ref(true)
const error = ref('')
const busyId = ref('')
let timer: ReturnType<typeof setInterval> | undefined

// Wartezeit neuer Bestellungen im Dashboard; die Uhr tickt minütlich mit.
const now = ref(Date.now())
let clock: ReturnType<typeof setInterval> | undefined
const waitingMinutes = (o: Order) => Math.max(0, Math.floor((now.value - new Date(o.createdAt).getTime()) / 60_000))

const OPEN: OrderStatus[] = ['pending', 'confirmed', 'preparing', 'ready', 'on_the_way']
/** Im Dashboard stehen offene Bestellungen oben, die älteste zuerst (sie warten am längsten); Abgeschlossene folgen, neueste zuerst. */
const sorted = computed(() => {
  if (!props.manage) return orders.value
  const time = (o: Order) => new Date(o.createdAt).getTime()
  const open = orders.value.filter((o) => OPEN.includes(o.status)).sort((a, b) => time(a) - time(b))
  const done = orders.value.filter((o) => !OPEN.includes(o.status)).sort((a, b) => time(b) - time(a))
  return [...open, ...done]
})

// Ton bei neuen Bestellungen: Browser erlauben Audio erst nach einer Handlung, daher wird er per Schalter aktiviert.
// Nur im Speicher: gilt bis zum Neuladen (kein localStorage).
const soundOn = ref(false)
let audio: AudioContext | undefined
let knownPending: Set<string> | null = null

function beep() {
  try {
    audio ??= new AudioContext()
    const osc = audio.createOscillator()
    const gain = audio.createGain()
    osc.frequency.value = 880
    gain.gain.setValueAtTime(0.15, audio.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.4)
    osc.connect(gain).connect(audio.destination)
    osc.start()
    osc.stop(audio.currentTime + 0.4)
  } catch {
    // Kein Audio verfügbar: der Hinweis bleibt dann rein visuell.
  }
}

function toggleSound() {
  soundOn.value = !soundOn.value
  if (soundOn.value) beep() // Vorschau und erlaubt Audio durch die Nutzerhandlung
}

function noticeNewOrders(list: Order[]) {
  const pending = new Set(list.filter((o) => o.status === 'pending').map((o) => o.id))
  if (knownPending && soundOn.value && [...pending].some((id) => !knownPending!.has(id))) beep()
  knownPending = pending
}

const filters: (OrderStatus | '')[] = ['', 'pending', 'confirmed', 'preparing', 'ready', 'on_the_way', 'delivered', 'cancelled']

async function load() {
  try {
    orders.value = await listOrders({ scope: props.scope, status: status.value, restaurant: props.restaurant })
    if (props.manage && status.value === '') noticeNewOrders(orders.value)
    error.value = ''
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
}

async function act(order: Order, target: OrderStatus) {
  if (target === 'cancelled' && !(await confirm({ title: t('Bestellung stornieren?'), message: t('Bestellung {id} wird storniert. Eine geleistete Zahlung wird erstattet.', { id: order.id }), confirmLabel: t('Bestellung stornieren'), danger: true }))) return
  busyId.value = order.id
  try {
    const updated = await setOrderStatus(order.id, target)
    orders.value = orders.value.map((o) => (o.id === updated.id ? updated : o))
    show(`${order.id}: ${t(ORDER_STATUS_LABELS[target])}`)
  } catch (e) {
    show(apiErrorMessage(e))
    await load()
  } finally {
    busyId.value = ''
  }
}

const dateTime = (iso: string) => new Date(iso).toLocaleString(intlLocale.value, { dateStyle: 'short', timeStyle: 'short' })

onMounted(() => {
  load()
  timer = setInterval(load, props.pollMs)
  clock = setInterval(() => (now.value = Date.now()), 30_000)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  clearInterval(clock)
})
watch([status, () => props.scope, () => props.restaurant], () => {
  loading.value = true
  load()
})
</script>

<template>
  <div class="space-y-4">
    <div class="flex flex-wrap gap-2" role="group" :aria-label="$t('Nach Status filtern')">
      <button v-for="f in filters" :key="f || 'all'" type="button" :class="chipClass(status === f)" :aria-pressed="status === f" @click="status = f">
        {{ f ? $t(ORDER_STATUS_LABELS[f]) : $t('Alle') }}
      </button>
    </div>

    <div v-if="manage" class="flex flex-wrap items-center justify-between gap-2 text-sm text-text-secondary">
      <span>{{ $t('Offene Bestellungen stehen oben, die älteste zuerst.') }}</span>
      <button
        type="button"
        class="inline-flex min-h-9 items-center gap-1.5 rounded-full border border-border-strong px-3 font-medium text-text-primary hover:bg-surface-2"
        :aria-pressed="soundOn"
        @click="toggleSound"
      >
        <Volume2 v-if="soundOn" class="size-4" aria-hidden="true" />
        <VolumeX v-else class="size-4" aria-hidden="true" />
        {{ soundOn ? $t('Ton bei neuen Bestellungen: an') : $t('Ton bei neuen Bestellungen: aus') }}
      </button>
    </div>

    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade Bestellungen …')" />
    <EmptyState v-else-if="!orders.length" :title="$t('Keine Bestellungen')" :text="$t('Für diese Auswahl gibt es aktuell keine Bestellungen.')" />

    <ul v-else class="space-y-3" data-testid="orders-list">
      <li
        v-for="o in sorted"
        :key="o.id"
        class="rounded-2xl bg-surface p-4 shadow-card"
        :class="manage && o.status === 'pending' ? 'border-2 border-cta' : 'border border-border'"
      >
        <div class="flex flex-wrap items-start justify-between gap-2">
          <div>
            <RouterLink :to="`/orders/${o.id}`" class="font-bold text-secondary hover:text-cta">{{ o.id }}</RouterLink>
            <p class="text-sm text-text-muted">{{ o.restaurantName }} · {{ dateTime(o.createdAt) }}</p>
          </div>
          <div class="text-right">
            <StatusBadge :status="o.status" data-testid="order-row-status" />
            <p
              v-if="manage && o.status === 'pending'"
              class="mt-1 inline-flex items-center gap-1 rounded-full bg-warning/10 px-2.5 py-0.5 text-xs font-semibold text-warning"
            >
              <Clock class="size-3.5" aria-hidden="true" />
              {{ waitingMinutes(o) < 1 ? $t('gerade eingegangen') : $t('wartet seit {n} Min.', { n: waitingMinutes(o) }) }}
            </p>
            <p v-if="o.issue?.status === 'open'" class="mt-1 rounded-full bg-danger/10 px-2.5 py-0.5 text-xs font-semibold text-danger" data-testid="order-row-issue">
              {{ manage ? $t('Problem gemeldet: Antwort offen') : $t('Problem gemeldet') }}
            </p>
            <p class="mt-1 font-bold">{{ formatPrice(o.total) }}</p>
          </div>
        </div>
        <ul class="mt-2 text-sm text-text-secondary">
          <li v-for="i in o.items" :key="i.id">
            {{ i.quantity }}× {{ $tc(i.name) }}<span v-if="i.options.length"> ({{ i.options.map((x) => $tc(x.name)).join(', ') }})</span>
            <span v-if="i.note" class="font-medium text-text-primary"> {{ $t('· Anmerkung: „{note}“', { note: i.note }) }}</span>
          </li>
        </ul>
        <p v-if="o.scheduledFor" class="mt-1 text-sm font-semibold text-text-primary">{{ $t('Wunschzeit: {scheduledFor} Uhr', { scheduledFor: dateTime(o.scheduledFor) }) }}</p>
        <p v-if="o.tip > 0 && manage" class="text-sm text-text-secondary">{{ $t('Trinkgeld: {tip}', { tip: formatPrice(o.tip) }) }}</p>
        <p v-if="manage" class="mt-2 text-xs text-text-muted">
          {{ o.delivery.name }}, {{ o.delivery.street }}, {{ o.delivery.zipCode }} {{ o.delivery.city }} · {{ o.delivery.phone }}
          <span v-if="o.delivery.note"> · „{{ o.delivery.note }}“</span>
        </p>
        <div v-if="!manage" class="mt-3">
          <AppButton size="sm" variant="secondary" @click="reorder(o)">{{ $t('Nochmal bestellen') }}</AppButton>
        </div>
        <div v-if="manage && o.allowedNext.length" class="mt-3 flex flex-wrap gap-2">
          <AppButton
            v-for="next in o.allowedNext"
            :key="next"
            :size="next === 'cancelled' ? 'sm' : 'md'"
            :variant="next === 'cancelled' ? 'outline' : 'primary'"
            :class="next === 'cancelled' ? '' : 'min-w-36 flex-1 sm:flex-none'"
            :disabled="busyId === o.id"
            @click="act(o, next)"
          >
            {{ $t(STATUS_ACTION_LABELS[next]) }}
          </AppButton>
        </div>
      </li>
    </ul>
  </div>
</template>
