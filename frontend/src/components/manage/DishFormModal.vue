<script setup lang="ts">
import { t } from '@/i18n'
import { Plus, Trash2 } from '@lucide/vue'
import { reactive, ref } from 'vue'
import AlertMessage from '@/components/common/AlertMessage.vue'
import AppButton from '@/components/common/AppButton.vue'
import AppModal from '@/components/common/AppModal.vue'
import { createDish, updateDish, type ManagedDish, type ManagedOptionGroup } from '@/services/manageApi'
import type { AllergenId, CourseType, DishDiet } from '@/types'
import { apiErrorMessage } from '@/utils/errors'
import { ALLERGEN_LABELS, COURSE_LABELS, DIET_LABELS } from '@/utils/labels'
import { inputClass } from '@/utils/ui'

const props = defineProps<{ restaurant: string; dish?: ManagedDish }>()
const emit = defineEmits<{ close: []; saved: [dish: ManagedDish] }>()

const courses = Object.keys(COURSE_LABELS) as CourseType[]
const diets = Object.keys(DIET_LABELS) as DishDiet[]
const allergens = Object.keys(ALLERGEN_LABELS) as AllergenId[]

type Kind = 'required' | 'single' | 'multi'

/** Formularsicht einer Auswahlgruppe: `kind` fasst Mindest- und Höchstzahl in eine verständliche Wahl zusammen. */
interface GroupForm {
  name: string
  kind: Kind
  max: number
  options: { name: string; price: number; isDefault: boolean }[]
}

const KIND_LABELS: Record<Kind, string> = {
  required: t('Pflicht: genau eine Option (z. B. Größe)'),
  single: t('Optional: höchstens eine Option'),
  multi: t('Optional: mehrere Optionen (z. B. Extras)'),
}

const toForm = (g: ManagedOptionGroup): GroupForm => ({
  name: g.name,
  kind: g.minSelect >= 1 ? 'required' : g.maxSelect > 1 ? 'multi' : 'single',
  max: g.maxSelect,
  options: g.options.map((o) => ({ name: o.name, price: o.price, isDefault: o.isDefault })),
})

const toGroup = (g: GroupForm): ManagedOptionGroup => ({
  name: g.name,
  minSelect: g.kind === 'required' ? 1 : 0,
  maxSelect: g.kind === 'multi' ? Math.max(2, Math.min(g.max, 10)) : 1,
  options: g.options.map((o, i) => ({
    name: o.name,
    price: o.price,
    // Pflichtgruppen brauchen genau eine kostenlose Standardoption (für Menüs aus dem Generator).
    isDefault: g.kind === 'required' && o.isDefault,
    ...(g.kind === 'required' && i === 0 && !g.options.some((x) => x.isDefault) ? { isDefault: true } : {}),
  })),
})

const form = reactive({
  name: props.dish?.name ?? '',
  description: props.dish?.description ?? '',
  price: props.dish?.price ?? 9.9,
  course: (props.dish?.course ?? 'main') as CourseType,
  diet: (props.dish?.diet ?? 'omnivore') as DishDiet,
  allergens: [...(props.dish?.allergens ?? [])] as AllergenId[],
  allergenInfoComplete: props.dish?.allergenInfoComplete ?? false,
  isAvailable: props.dish?.isAvailable ?? true,
  isPopular: props.dish?.isPopular ?? false,
  groups: (props.dish?.optionGroups ?? []).map(toForm),
})
const error = ref('')
const busy = ref(false)

function toggleAllergen(a: AllergenId) {
  form.allergens = form.allergens.includes(a) ? form.allergens.filter((x) => x !== a) : [...form.allergens, a]
}

const addGroup = () => form.groups.push({ name: '', kind: 'multi', max: 3, options: [{ name: '', price: 0, isDefault: false }] })

function setDefault(g: GroupForm, index: number) {
  g.options.forEach((o, i) => (o.isDefault = i === index))
}

function changeKind(g: GroupForm) {
  // Beim Wechsel zur Pflichtgruppe sofort eine Standardoption (die erste) festlegen.
  if (g.kind === 'required' && !g.options.some((o) => o.isDefault) && g.options[0]) setDefault(g, 0)
}

async function save() {
  error.value = ''
  busy.value = true
  try {
    const { groups, ...rest } = form
    const payload = { ...rest, restaurant: props.restaurant, optionGroups: groups.map(toGroup) }
    const saved = props.dish ? await updateDish(props.dish.id, payload) : await createDish(payload)
    emit('saved', saved)
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppModal :title="dish ? $t('Gericht bearbeiten') : $t('Gericht hinzufügen')" @close="emit('close')">
    <form class="space-y-4 px-6 pb-6 pt-14" @submit.prevent="save">
      <h2 class="text-xl font-bold text-secondary">{{ dish ? $t('Gericht bearbeiten') : $t('Gericht hinzufügen') }}</h2>

      <div>
        <label for="d-name" class="mb-1 block text-sm font-medium">{{ $t('Name') }}</label>
        <input id="d-name" v-model="form.name" required maxlength="120" :class="inputClass" />
      </div>
      <div>
        <label for="d-desc" class="mb-1 block text-sm font-medium">{{ $t('Beschreibung') }}</label>
        <textarea id="d-desc" v-model="form.description" rows="2" :class="inputClass" />
      </div>
      <div class="grid grid-cols-3 gap-3">
        <div>
          <label for="d-price" class="mb-1 block text-sm font-medium">{{ $t('Preis (€)') }}</label>
          <input id="d-price" v-model.number="form.price" type="number" step="0.01" min="0.01" max="999" required :class="inputClass" />
        </div>
        <div>
          <label for="d-course" class="mb-1 block text-sm font-medium">{{ $t('Gang') }}</label>
          <select id="d-course" v-model="form.course" :class="inputClass">
            <option v-for="c in courses" :key="c" :value="c">{{ $t(COURSE_LABELS[c]) }}</option>
          </select>
        </div>
        <div>
          <label for="d-diet" class="mb-1 block text-sm font-medium">{{ $t('Ernährung') }}</label>
          <select id="d-diet" v-model="form.diet" :class="inputClass">
            <option v-for="d in diets" :key="d" :value="d">{{ $t(DIET_LABELS[d]) }}</option>
          </select>
        </div>
      </div>

      <fieldset>
        <legend class="mb-1 text-sm font-medium">{{ $t('Allergene') }}</legend>
        <div class="flex flex-wrap gap-2">
          <label v-for="a in allergens" :key="a" class="flex min-h-9 cursor-pointer items-center gap-1.5 rounded-full border border-border-strong px-3 py-1 text-sm has-[:checked]:border-cta has-[:checked]:bg-primary-light">
            <input type="checkbox" class="size-3.5 accent-primary" :checked="form.allergens.includes(a)" @change="toggleAllergen(a)" /> {{ $t(ALLERGEN_LABELS[a]) }}
          </label>
        </div>
        <label class="mt-2 flex items-start gap-2 text-sm">
          <input v-model="form.allergenInfoComplete" type="checkbox" class="mt-0.5 size-4 accent-primary" />
          <span>{{ $t('Allergenangaben sind vollständig geprüft') }}<span class="block text-xs text-text-secondary">{{ $t('Nur dann zeigt die App „keine Allergene“ an; sonst steht dort „unvollständig“.') }}</span></span>
        </label>
      </fieldset>

      <fieldset class="space-y-3">
        <legend class="text-sm font-medium">{{ $t('Auswahlgruppen (Größe, Extras, …)') }}</legend>
        <p class="text-xs text-text-secondary">{{ $t('Preise sind Aufschläge auf den Gerichtpreis. Bei Pflichtgruppen steckt die Standardoption in Menüs aus dem Generator und muss 0 € kosten.') }}</p>

        <div v-for="(g, gi) in form.groups" :key="gi" class="space-y-2 rounded-xl border border-border-strong p-3">
          <div class="flex gap-2">
            <input v-model="g.name" :aria-label="$t('Gruppe {gi} Name', { gi: gi + 1 })" required maxlength="60" :placeholder="$t('z. B. Größe')" :class="inputClass" />
            <button type="button" class="grid size-11 shrink-0 place-items-center text-text-muted hover:text-danger" :aria-label="$t('Gruppe {gi} entfernen', { gi: gi + 1 })" @click="form.groups.splice(gi, 1)"><Trash2 class="size-4" aria-hidden="true" /></button>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <select v-model="g.kind" :aria-label="$t('Gruppe {gi} Art', { gi: gi + 1 })" :class="[inputClass, 'w-auto flex-1']" @change="changeKind(g)">
              <option v-for="(label, k) in KIND_LABELS" :key="k" :value="k">{{ $t(label) }}</option>
            </select>
            <label v-if="g.kind === 'multi'" class="flex items-center gap-1.5 text-sm">{{ $t('höchstens') }}
              <input v-model.number="g.max" type="number" min="2" max="10" :aria-label="$t('Gruppe {gi} Höchstzahl', { gi: gi + 1 })" class="w-16 rounded-lg border border-border-strong bg-background px-2 py-1.5" />
            </label>
          </div>
          <div v-for="(o, oi) in g.options" :key="oi" class="flex items-center gap-2">
            <input v-if="g.kind === 'required'" type="radio" :name="`default-${gi}`" class="size-5 accent-primary" :checked="o.isDefault" :aria-label="$t('{Option} als Standard', { Option: o.name || $t('Option') })" @change="setDefault(g, oi)" />
            <input v-model="o.name" :aria-label="$t('Gruppe {gi} Option {oi} Name', { gi: gi + 1, oi: oi + 1 })" required maxlength="80" :placeholder="$t('z. B. Groß (32 cm)')" :class="inputClass" />
            <input v-model.number="o.price" :aria-label="$t('Gruppe {gi} Option {oi} Aufpreis', { gi: gi + 1, oi: oi + 1 })" type="number" step="0.10" min="0" max="99" required class="w-24 shrink-0 rounded-xl border border-border-strong bg-background px-3 py-2.5 text-sm" />
            <button type="button" class="grid size-11 shrink-0 place-items-center text-text-muted hover:text-danger" :aria-label="$t('Option {oi} entfernen', { oi: oi + 1 })" @click="g.options.splice(oi, 1)"><Trash2 class="size-4" aria-hidden="true" /></button>
          </div>
          <AppButton variant="ghost" size="sm" @click="g.options.push({ name: '', price: 0, isDefault: false })"><Plus class="size-4" aria-hidden="true" /> {{ $t('Option hinzufügen') }}</AppButton>
        </div>

        <AppButton variant="ghost" size="sm" @click="addGroup"><Plus class="size-4" aria-hidden="true" /> {{ $t('Auswahlgruppe hinzufügen') }}</AppButton>
      </fieldset>

      <div class="flex flex-wrap gap-x-6 gap-y-2 text-sm">
        <label class="flex items-center gap-2"><input v-model="form.isAvailable" type="checkbox" class="size-4 accent-primary" /> {{ $t('Verfügbar') }}</label>
        <label class="flex items-center gap-2"><input v-model="form.isPopular" type="checkbox" class="size-4 accent-primary" /> {{ $t('Als beliebt hervorheben') }}</label>
      </div>

      <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
      <div class="flex gap-2">
        <AppButton type="submit" :disabled="busy">{{ busy ? $t('Speichern …') : $t('Speichern') }}</AppButton>
        <AppButton variant="outline" @click="emit('close')">{{ $t('Abbrechen') }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
