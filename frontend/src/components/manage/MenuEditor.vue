<script setup lang="ts">
import { t } from '@/i18n'
import { CircleCheck, CircleOff, Pencil, Trash2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import DietBadge from '@/components/common/DietBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import DishFormModal from '@/components/manage/DishFormModal.vue'
import { useToast } from '@/composables/useToast'
import { loadCatalog } from '@/data/catalog'
import { deleteDish, listDishes, updateDish, type ManagedDish } from '@/services/manageApi'
import type { CourseType } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { COURSE_LABELS } from '@/utils/labels'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import { useConfirm } from '@/composables/useConfirm'

const props = defineProps<{ restaurant: string }>()
const { show } = useToast()
const { confirm } = useConfirm()

const dishes = ref<ManagedDish[]>([])
const loading = ref(true)
const error = ref('')
const editing = ref<ManagedDish | null>(null)
const creating = ref(false)
const priceDrafts = ref<Record<number, string>>({})

const sections = computed(() =>
  (Object.keys(COURSE_LABELS) as CourseType[])
    .map((course) => ({ course, dishes: dishes.value.filter((d) => d.course === course) }))
    .filter((s) => s.dishes.length),
)

async function load() {
  loading.value = true
  try {
    dishes.value = await listDishes(props.restaurant)
    error.value = ''
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
}

function replace(updated: ManagedDish) {
  const i = dishes.value.findIndex((d) => d.id === updated.id)
  if (i >= 0) dishes.value[i] = updated
  else dishes.value.push(updated)
  void loadCatalog({ silent: true }) // öffentliche Speisekarte aktuell halten
}

async function toggleAvailability(d: ManagedDish) {
  try {
    replace(await updateDish(d.id, { isAvailable: !d.isAvailable }))
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

async function commitPrice(d: ManagedDish) {
  const raw = priceDrafts.value[d.id]
  delete priceDrafts.value[d.id]
  if (raw === undefined) return
  const price = Number(raw.replace(',', '.'))
  if (!Number.isFinite(price) || price <= 0 || price === d.price) return
  try {
    replace(await updateDish(d.id, { price }))
    show(t('Preis von {name} geändert', { name: d.name }))
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

async function remove(d: ManagedDish) {
  if (!(await confirm({ title: t('Gericht entfernen?'), message: t('„{name}“ verschwindet aus der Speisekarte. Bestehende Bestellungen bleiben unverändert.', { name: d.name }), confirmLabel: t('Gericht entfernen'), danger: true }))) return
  try {
    await deleteDish(d.id)
    dishes.value = dishes.value.filter((x) => x.id !== d.id)
    void loadCatalog({ silent: true })
    show(t('Gericht entfernt'))
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

function saved(d: ManagedDish) {
  replace(d)
  editing.value = null
  creating.value = false
  show(t('Gericht gespeichert'))
}

watch(() => props.restaurant, load, { immediate: true })
</script>

<template>
  <section class="space-y-4" aria-labelledby="menu-heading">
    <div class="flex items-center justify-between">
      <h2 id="menu-heading" class="text-lg font-bold text-secondary">{{ $t('Speisekarte') }}</h2>
      <AppButton size="sm" @click="creating = true">{{ $t('Gericht hinzufügen') }}</AppButton>
    </div>

    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade Speisekarte …')" />
    <EmptyState v-else-if="!dishes.length" :title="$t('Noch keine Gerichte')" :text="$t('Lege das erste Gericht an.')" />

    <div v-for="s in sections" :key="s.course">
      <h3 class="mb-2 text-sm font-bold uppercase tracking-wide text-text-muted">{{ $t(COURSE_LABELS[s.course]) }}</h3>
      <ul class="divide-y divide-divider rounded-2xl border border-border bg-surface shadow-card" data-testid="dish-list">
        <li v-for="d in s.dishes" :key="d.id" class="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3" :class="d.isAvailable ? '' : 'bg-surface-2/60'">
          <div class="min-w-0 flex-1">
            <p class="flex flex-wrap items-center gap-2 font-semibold text-secondary" :class="d.isAvailable ? '' : 'text-text-muted line-through'">
              {{ $tc(d.name) }} <DietBadge :diet="d.diet" />
              <span v-if="!d.allergenInfoComplete" class="rounded-full bg-warning/10 px-2 py-0.5 text-xs font-medium text-warning no-underline">{{ $t('Allergene ungeprüft') }}</span>
            </p>
            <p class="truncate text-xs text-text-muted">{{ $tc(d.description) }}</p>
          </div>
          <label class="flex items-center gap-1 text-sm">
            <span class="sr-only">{{ $t('Preis von {name}', { name: d.name }) }}</span>
            <input
              :value="priceDrafts[d.id] ?? d.price.toFixed(2)"
              inputmode="decimal"
              class="w-20 rounded-lg border border-border-strong bg-background px-2 py-1 text-right text-sm"
              @input="priceDrafts[d.id] = ($event.target as HTMLInputElement).value"
              @blur="commitPrice(d)"
              @keydown.enter.prevent="commitPrice(d)"
            />
            €
          </label>
          <span class="inline-flex w-28 items-center gap-1.5 text-sm font-semibold" :class="d.isAvailable ? 'text-success' : 'text-text-secondary'">
            <component :is="d.isAvailable ? CircleCheck : CircleOff" class="size-4" aria-hidden="true" />
            {{ d.isAvailable ? $t('Verfügbar') : $t('Ausverkauft') }}
          </span>
          <button
            type="button"
            role="switch"
            :aria-checked="d.isAvailable"
            :aria-label="$t('{name} verfügbar', { name: d.name })"
            class="relative h-6 w-11 rounded-full transition-colors"
            :class="d.isAvailable ? 'bg-success' : 'border-2 border-border-strong bg-surface'"
            @click="toggleAvailability(d)"
          >
            <span class="absolute left-0.5 top-0.5 size-5 rounded-full shadow transition-transform" :class="d.isAvailable ? 'translate-x-5 bg-white' : '-translate-x-0.5 bg-border-strong'" />
          </button>
          <div class="flex gap-1">
            <button type="button" class="grid size-8 place-items-center rounded-full text-text-secondary hover:bg-surface-2" :aria-label="$t('{name} bearbeiten', { name: $tc(d.name) })" @click="editing = d"><Pencil class="size-4" /></button>
            <button type="button" class="grid size-8 place-items-center rounded-full text-text-secondary hover:bg-surface-2 hover:text-danger" :aria-label="$t('{name} entfernen', { name: $tc(d.name) })" @click="remove(d)"><Trash2 class="size-4" /></button>
          </div>
        </li>
      </ul>
    </div>

    <p class="text-xs text-text-muted">{{ $t('Preis ändern: Wert eintragen und Enter drücken. Der Schalter blendet ein Gericht sofort aus (z. B. wenn es ausverkauft ist).') }}</p>

    <DishFormModal v-if="creating" :restaurant="restaurant" @close="creating = false" @saved="saved" />
    <DishFormModal v-if="editing" :restaurant="restaurant" :dish="editing" @close="editing = null" @saved="saved" />
  </section>
</template>
