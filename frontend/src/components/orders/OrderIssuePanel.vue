<script setup lang="ts">
import { t } from '@/i18n'
import { computed, ref } from 'vue'
import AlertMessage from '@/components/common/AlertMessage.vue'
import AppButton from '@/components/common/AppButton.vue'
import { useToast } from '@/composables/useToast'
import { useOrdersStore } from '@/stores/orders'
import type { IssueReason, Order } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { formatPrice } from '@/utils/format'
import { ISSUE_REASON_LABELS, ISSUE_STATUS_LABELS } from '@/utils/labels'

/**
 * Hilfe nach der Lieferung. Kunden melden ein Problem in drei Schritten (Grund, betroffene Artikel,
 * Anmerkung); Restaurant oder Administrator erstatten oder lehnen mit Begründung ab. Der Server prüft Frist,
 * Rechte und Höchstbetrag, die Oberfläche zeigt nur, was erlaubt ist.
 */
const props = defineProps<{ order: Order; token?: string | null }>()
const emit = defineEmits<{ updated: [order: Order] }>()

const orders = useOrdersStore()
const { show } = useToast()

const REASONS = Object.keys(ISSUE_REASON_LABELS) as IssueReason[]
// Nur bei diesen Gründen geht es um bestimmte Artikel.
const ITEM_REASONS: IssueReason[] = ['missing_item', 'wrong_item', 'quality']

const open = ref(false)
const reason = ref<IssueReason>('missing_item')
const itemIds = ref<number[]>([])
const message = ref('')
const busy = ref(false)
const error = ref('')

const needsItems = computed(() => ITEM_REASONS.includes(reason.value))
const itemsMissing = computed(() => needsItems.value && itemIds.value.length === 0)
const issue = computed(() => props.order.issue)
const issueItems = computed(() => props.order.items.filter((i) => issue.value?.items.includes(i.id)))

async function submit() {
  if (itemsMissing.value) {
    error.value = ''
    showItemsError.value = true
    return
  }
  busy.value = true
  error.value = ''
  try {
    const updated = await orders.reportIssue(props.order.id, { reason: reason.value, items: needsItems.value ? itemIds.value : [], message: message.value.trim() }, props.token)
    emit('updated', updated)
    open.value = false
    show(t('Danke, deine Meldung ist eingegangen.'))
  } catch (e) {
    error.value = apiErrorMessage(e, { fallback: 'Die Meldung konnte nicht gesendet werden.' })
  } finally {
    busy.value = false
  }
}
const showItemsError = ref(false)

// Entscheidung des Restaurants
const refund = ref('')
const note = ref('')
const refundValue = computed(() => refund.value.trim() === '' ? (issue.value?.suggestedRefund ?? 0) : Number(refund.value.replace(',', '.')))
const refundInvalid = computed(() => !Number.isFinite(refundValue.value) || refundValue.value <= 0 || refundValue.value > props.order.total)

async function decide(decision: 'approve' | 'reject') {
  if (decision === 'approve' && refundInvalid.value) {
    error.value = refundValue.value > props.order.total ? t('Die Erstattung darf den Bestellwert nicht übersteigen.') : t('Bitte gib einen Erstattungsbetrag über 0 € an.')
    return
  }
  if (decision === 'reject' && !note.value.trim()) {
    error.value = t('Bitte nenne dem Kunden einen Grund für die Ablehnung.')
    return
  }
  busy.value = true
  error.value = ''
  try {
    const updated = await orders.resolveIssue(props.order.id, { decision, refundAmount: decision === 'approve' ? refundValue.value : null, note: note.value.trim() })
    emit('updated', updated)
    show(decision === 'approve' ? t('Erstattung gebucht.') : t('Meldung abgelehnt.'))
  } catch (e) {
    error.value = apiErrorMessage(e, { fallback: 'Die Entscheidung konnte nicht gespeichert werden.' })
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section v-if="issue || order.canReportIssue" class="space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card" aria-labelledby="issue-heading" data-testid="issue-panel">
    <h2 id="issue-heading" class="font-bold text-secondary">{{ issue ? $t('Dein Problem mit dieser Bestellung') : $t('Gab es ein Problem?') }}</h2>

    <template v-if="issue">
      <p class="flex flex-wrap items-center gap-2 text-sm">
        <strong>{{ $t(ISSUE_REASON_LABELS[issue.reason]) }}</strong>
        <span
          class="rounded-full px-2.5 py-0.5 text-xs font-semibold"
          :class="issue.status === 'approved' ? 'bg-success/10 text-success' : issue.status === 'rejected' ? 'bg-danger/10 text-danger' : 'bg-surface-2 text-text-secondary'"
          data-testid="issue-status"
        >{{ $t(ISSUE_STATUS_LABELS[issue.status]) }}</span>
      </p>
      <ul v-if="issueItems.length" class="list-disc pl-5 text-sm text-text-secondary">
        <li v-for="i in issueItems" :key="i.id">{{ i.quantity }}× {{ $tc(i.name) }}</li>
      </ul>
      <p v-if="issue.message" class="text-sm text-text-secondary">{{ $t('Anmerkung: „{note}“', { note: issue.message }) }}</p>
      <p v-if="issue.status === 'open'" class="text-sm text-text-secondary">{{ $t('Das Restaurant prüft deine Meldung. Die Antwort steht hier.') }}</p>
      <p v-if="issue.status === 'approved'" class="text-sm font-semibold text-success" data-testid="issue-refund">{{ $t('Erstattet: {amount}', { amount: formatPrice(issue.refundAmount) }) }}</p>
      <p v-if="issue.resolutionNote" class="text-sm text-text-secondary">{{ $t('Antwort des Restaurants: „{note}“', { note: issue.resolutionNote }) }}</p>

      <form v-if="order.canResolveIssue" class="space-y-3 border-t border-divider pt-3" @submit.prevent>
        <p class="text-sm font-semibold text-secondary">{{ $t('Entscheidung des Restaurants') }}</p>
        <label class="block text-sm">
          {{ $t('Erstattung in €') }}
          <input v-model="refund" inputmode="decimal" :placeholder="formatPrice(issue.suggestedRefund)" class="mt-1 w-40 rounded-lg border border-border-strong bg-background px-3 py-2" />
          <span class="mt-1 block text-xs text-text-secondary">{{ $t('Vorschlag: Summe der gemeldeten Artikel. Höchstens {max}.', { max: formatPrice(order.total) }) }}</span>
        </label>
        <label class="block text-sm">
          {{ $t('Antwort an den Kunden') }}
          <textarea v-model="note" rows="2" maxlength="300" class="mt-1 w-full rounded-lg border border-border-strong bg-background px-3 py-2" />
        </label>
        <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
        <div class="flex flex-wrap gap-2">
          <AppButton size="sm" :disabled="busy" @click="decide('approve')">{{ $t('Erstatten') }}</AppButton>
          <AppButton size="sm" variant="outline" :disabled="busy" @click="decide('reject')">{{ $t('Ablehnen') }}</AppButton>
        </div>
      </form>
    </template>

    <template v-else>
      <AppButton v-if="!open" variant="outline" size="sm" @click="open = true">{{ $t('Problem melden') }}</AppButton>
      <form v-else class="space-y-4" @submit.prevent="submit">
        <fieldset class="space-y-2">
          <legend class="text-sm font-semibold text-secondary">{{ $t('Was ist passiert?') }}</legend>
          <div class="flex flex-wrap gap-2">
            <label
              v-for="r in REASONS"
              :key="r"
              class="cursor-pointer rounded-full border px-3.5 py-1.5 text-sm font-medium has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2"
              :class="reason === r ? 'border-cta bg-cta text-white' : 'border-border bg-surface text-text-secondary hover:bg-surface-2'"
            >
              <input v-model="reason" type="radio" name="issue-reason" :value="r" class="sr-only" />
              {{ $t(ISSUE_REASON_LABELS[r]) }}
            </label>
          </div>
        </fieldset>

        <fieldset v-if="needsItems" class="space-y-1.5">
          <legend class="text-sm font-semibold text-secondary">{{ $t('Welche Artikel?') }}</legend>
          <label v-for="i in order.items" :key="i.id" class="flex items-center gap-2 text-sm">
            <input v-model="itemIds" type="checkbox" :value="i.id" class="size-4 accent-primary" @change="showItemsError = false" />
            {{ i.quantity }}× {{ $tc(i.name) }} <span class="text-text-secondary">({{ formatPrice(i.lineTotal) }})</span>
          </label>
          <p v-if="showItemsError && itemsMissing" class="text-sm text-danger" role="alert">{{ $t('Bitte wähle mindestens einen Artikel.') }}</p>
        </fieldset>

        <label class="block text-sm">
          <span class="font-semibold text-secondary">{{ $t('Anmerkung (optional)') }}</span>
          <textarea v-model="message" rows="3" maxlength="500" class="mt-1 w-full rounded-lg border border-border-strong bg-background px-3 py-2" />
        </label>

        <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
        <div class="flex flex-wrap gap-2">
          <AppButton type="submit" size="sm" :disabled="busy">{{ $t('Erstattung anfragen') }}</AppButton>
          <AppButton type="button" size="sm" variant="outline" @click="open = false">{{ $t('Abbrechen') }}</AppButton>
        </div>
        <p class="text-xs text-text-secondary">{{ $t('Du kannst ein Problem bis 7 Tage nach der Lieferung melden. Das Restaurant antwortet hier.') }}</p>
      </form>
    </template>
  </section>
</template>
