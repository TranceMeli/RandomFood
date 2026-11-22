<script setup lang="ts">
import { t } from '@/i18n'
import { reactive, ref, watch } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import { useToast } from '@/composables/useToast'
import { cuisines, loadCatalog } from '@/data/catalog'
import { listUsers, saveHours, updateRestaurant, type HoursEntry, type ManagedRestaurant, type ManagedUser } from '@/services/manageApi'
import { apiErrorMessage } from '@/utils/errors'
import { WEEKDAY_LABELS } from '@/utils/labels'
import { chipClass, inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'

const props = defineProps<{ restaurant: ManagedRestaurant; admin?: boolean }>()
const emit = defineEmits<{ updated: [restaurant: ManagedRestaurant] }>()
const { show } = useToast()

const form = reactive({
  name: '',
  description: '',
  address: '',
  phone: '',
  deliveryFee: 0,
  minOrder: 0,
  etaMin: 20,
  etaMax: 40,
  isActive: true,
  cuisines: [] as string[],
  owner: null as number | null,
})
const hours = ref<HoursEntry[]>([])
const owners = ref<ManagedUser[]>([])
const error = ref('')
const hoursError = ref('')

function fill(r: ManagedRestaurant) {
  Object.assign(form, {
    name: r.name,
    description: r.description,
    address: r.address,
    phone: r.phone,
    deliveryFee: r.deliveryFee,
    minOrder: r.minOrder,
    etaMin: r.etaMin,
    etaMax: r.etaMax,
    isActive: r.isActive,
    cuisines: [...r.cuisines],
    owner: r.owner,
  })
  hours.value = r.hours.map((h) => ({ ...h }))
}

watch(() => props.restaurant, fill, { immediate: true })
if (props.admin) listUsers({ role: 'restaurant' }).then((u) => (owners.value = u)).catch(() => undefined)

function toggleCuisine(id: string) {
  form.cuisines = form.cuisines.includes(id) ? form.cuisines.filter((c) => c !== id) : [...form.cuisines, id]
}

async function save() {
  error.value = ''
  try {
    const patch = props.admin ? { ...form } : { ...form, cuisines: undefined, owner: undefined }
    const updated = await updateRestaurant(props.restaurant.id, patch)
    show(t('Restaurant gespeichert'))
    void loadCatalog({ silent: true })
    emit('updated', updated)
  } catch (e) {
    error.value = apiErrorMessage(e)
  }
}

const isClosed = (h: HoursEntry) => h.opens === null
function setClosed(h: HoursEntry, closed: boolean) {
  h.opens = closed ? null : '11:00'
  h.closes = closed ? null : '22:00'
}

async function submitHours() {
  hoursError.value = ''
  try {
    const updated = await saveHours(props.restaurant.id, hours.value)
    show(t('Öffnungszeiten gespeichert'))
    void loadCatalog({ silent: true })
    emit('updated', updated)
  } catch (e) {
    hoursError.value = apiErrorMessage(e)
  }
}
</script>

<template>
  <div class="grid items-start gap-6 lg:grid-cols-2">
    <form class="space-y-4 rounded-2xl border border-border bg-surface p-5 shadow-card" @submit.prevent="save">
      <h2 class="font-bold text-secondary">{{ $t('Restaurantdaten') }}</h2>
      <div>
        <label for="r-name" class="mb-1 block text-sm font-medium">{{ $t('Name') }}</label>
        <input id="r-name" v-model="form.name" required :class="inputClass" />
      </div>
      <div>
        <label for="r-desc" class="mb-1 block text-sm font-medium">{{ $t('Beschreibung') }}</label>
        <textarea id="r-desc" v-model="form.description" rows="3" :class="inputClass" />
      </div>
      <div>
        <label for="r-addr" class="mb-1 block text-sm font-medium">{{ $t('Adresse') }}</label>
        <input id="r-addr" v-model="form.address" :class="inputClass" />
      </div>
      <div>
        <label for="r-phone" class="mb-1 block text-sm font-medium">{{ $t('Telefon (für Rückfragen von Kunden)') }}</label>
        <input id="r-phone" v-model="form.phone" type="tel" autocomplete="tel" :class="inputClass" />
      </div>
      <div class="grid grid-cols-2 gap-3">
        <div>
          <label for="r-fee" class="mb-1 block text-sm font-medium">{{ $t('Liefergebühr (€)') }}</label>
          <input id="r-fee" v-model.number="form.deliveryFee" type="number" step="0.10" min="0" required :class="inputClass" />
        </div>
        <div>
          <label for="r-min" class="mb-1 block text-sm font-medium">{{ $t('Mindestbestellwert (€)') }}</label>
          <input id="r-min" v-model.number="form.minOrder" type="number" step="0.50" min="0" required :class="inputClass" />
        </div>
        <div>
          <label for="r-eta1" class="mb-1 block text-sm font-medium">{{ $t('Lieferzeit von (Min.)') }}</label>
          <input id="r-eta1" v-model.number="form.etaMin" type="number" min="0" required :class="inputClass" />
        </div>
        <div>
          <label for="r-eta2" class="mb-1 block text-sm font-medium">{{ $t('Lieferzeit bis (Min.)') }}</label>
          <input id="r-eta2" v-model.number="form.etaMax" type="number" min="0" required :class="inputClass" />
        </div>
      </div>
      <label class="flex items-start gap-2 text-sm">
        <input v-model="form.isActive" type="checkbox" class="mt-0.5 size-4 accent-primary" />
        <span>{{ $t('Restaurant ist aktiv') }}<span class="block text-xs text-text-muted">{{ $t('Deaktiviert erscheint es nicht mehr in der App und nimmt keine Bestellungen an.') }}</span></span>
      </label>

      <template v-if="admin">
        <fieldset>
          <legend class="mb-1 text-sm font-medium">{{ $t('Küchenrichtungen') }}</legend>
          <div class="flex flex-wrap gap-2">
            <button v-for="c in cuisines" :key="c.id" type="button" :class="chipClass(form.cuisines.includes(c.id))" :aria-pressed="form.cuisines.includes(c.id)" @click="toggleCuisine(c.id)">
              {{ c.emoji }} {{ $t(c.name) }}
            </button>
          </div>
        </fieldset>
        <div>
          <label for="r-owner" class="mb-1 block text-sm font-medium">{{ $t('Besitzer (Restaurant-Konto)') }}</label>
          <select id="r-owner" v-model="form.owner" :class="inputClass">
            <option :value="null">{{ $t('– niemand –') }}</option>
            <option v-for="u in owners" :key="u.id" :value="u.id">{{ u.username }} ({{ u.email }})</option>
          </select>
        </div>
      </template>

      <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
      <AppButton type="submit">{{ $t('Speichern') }}</AppButton>
    </form>

    <form class="space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card" @submit.prevent="submitHours">
      <h2 class="font-bold text-secondary">{{ $t('Öffnungszeiten') }}</h2>
      <div v-for="h in hours" :key="h.weekday" class="flex flex-wrap items-center gap-2 text-sm">
        <span class="w-24 font-medium">{{ $t(WEEKDAY_LABELS[h.weekday]) }}</span>
        <label class="flex items-center gap-1.5"><input type="checkbox" class="size-4 accent-primary" :checked="isClosed(h)" @change="setClosed(h, ($event.target as HTMLInputElement).checked)" /> {{ $t('Ruhetag') }}</label>
        <template v-if="!isClosed(h)">
          <input v-model="h.opens" type="time" required :aria-label="$t('{day} öffnet', { day: $t(WEEKDAY_LABELS[h.weekday]) })" class="rounded-lg border border-border-strong bg-background px-2 py-1" />
          –
          <input v-model="h.closes" type="time" required :aria-label="$t('{day} schließt', { day: $t(WEEKDAY_LABELS[h.weekday]) })" class="rounded-lg border border-border-strong bg-background px-2 py-1" />
        </template>
      </div>
      <AlertMessage v-if="hoursError" variant="danger">{{ hoursError }}</AlertMessage>
      <AppButton type="submit">{{ $t('Öffnungszeiten speichern') }}</AppButton>
    </form>
  </div>
</template>
