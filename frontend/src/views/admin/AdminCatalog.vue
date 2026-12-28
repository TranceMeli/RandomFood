<script setup lang="ts">
import { t } from '@/i18n'
import { onMounted, reactive, ref } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import { useToast } from '@/composables/useToast'
import { loadCatalog } from '@/data/catalog'
import {
  createCuisine,
  deleteCuisine,
  listCategories,
  listCuisines,
  updateCategory,
  updateCuisine,
  type ManagedCategory,
  type ManagedCuisine,
} from '@/services/manageApi'
import { apiErrorMessage } from '@/utils/errors'
import { inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'
import { useConfirm } from '@/composables/useConfirm'

const { show } = useToast()
const { confirm } = useConfirm()
const cuisines = ref<ManagedCuisine[]>([])
const categories = ref<ManagedCategory[]>([])
const error = ref('')
const draft = reactive({ name: '', emoji: '', hue: 30, sortOrder: 50 })
const draftError = ref('')

async function load() {
  try {
    ;[cuisines.value, categories.value] = await Promise.all([listCuisines(), listCategories()])
  } catch (e) {
    error.value = apiErrorMessage(e)
  }
}

const refreshPublic = () => loadCatalog({ silent: true })

async function add() {
  draftError.value = ''
  try {
    await createCuisine({ ...draft })
    Object.assign(draft, { name: '', emoji: '', hue: 30, sortOrder: 50 })
    show(t('Küche angelegt'))
    await Promise.all([load(), refreshPublic()])
  } catch (e) {
    draftError.value = apiErrorMessage(e)
  }
}

async function saveCuisine(c: ManagedCuisine) {
  try {
    await updateCuisine(c.id, c)
    show(t('{name} gespeichert', { name: c.name }))
    await refreshPublic()
  } catch (e) {
    show(apiErrorMessage(e))
    await load()
  }
}

async function removeCuisine(c: ManagedCuisine) {
  if (!(await confirm({ title: t('Küche löschen?'), message: t('„{name}“ wird entfernt. Küchen mit zugeordneten Restaurants lassen sich nicht löschen.', { name: c.name }), confirmLabel: t('Küche löschen'), danger: true }))) return
  try {
    await deleteCuisine(c.id)
    show(t('Küche gelöscht'))
    await Promise.all([load(), refreshPublic()])
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

async function saveCategory(c: ManagedCategory) {
  try {
    await updateCategory(c.id, c)
    show(t('{name} gespeichert', { name: c.name }))
  } catch (e) {
    show(apiErrorMessage(e))
    await load()
  }
}

onMounted(load)
</script>

<template>
  <div class="space-y-8">
    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>

    <section class="space-y-3" aria-labelledby="cuisines-heading">
      <h2 id="cuisines-heading" class="text-lg font-bold text-secondary">{{ $t('Küchenrichtungen') }}</h2>
      <ul class="divide-y divide-divider rounded-2xl border border-border bg-surface shadow-card" data-testid="cuisine-list">
        <li v-for="c in cuisines" :key="c.id" class="flex flex-wrap items-center gap-2 px-4 py-3">
          <input v-model="c.emoji" :aria-label="$t('Symbol {id}', { id: c.id })" maxlength="8" class="w-14 rounded-lg border border-border-strong bg-background px-2 py-1 text-center" />
          <input v-model="c.name" :aria-label="$t('Name {id}', { id: c.id })" required class="min-w-32 flex-1 rounded-lg border border-border-strong bg-background px-2 py-1" />
          <label class="flex items-center gap-1 text-xs text-text-muted">{{ $t('Farbton') }} <input v-model.number="c.hue" type="number" min="0" max="360" class="w-16 rounded-lg border border-border-strong bg-background px-2 py-1 text-sm text-text-primary" /></label>
          <label class="flex items-center gap-1 text-xs text-text-muted">{{ $t('Reihenfolge') }} <input v-model.number="c.sortOrder" type="number" min="0" class="w-16 rounded-lg border border-border-strong bg-background px-2 py-1 text-sm text-text-primary" /></label>
          <AppButton size="sm" variant="secondary" @click="saveCuisine(c)">{{ $t('Speichern') }}</AppButton>
          <button type="button" class="rounded-full px-3 py-1 text-sm text-text-secondary hover:bg-surface-2 hover:text-danger" :aria-label="$t('{name} löschen', { name: c.name })" @click="removeCuisine(c)">{{ $t('Löschen') }}</button>
        </li>
      </ul>

      <form class="flex flex-wrap items-end gap-2 rounded-2xl border border-border bg-surface p-4 shadow-card" @submit.prevent="add">
        <div class="w-20"><label for="c-emoji" class="mb-1 block text-xs font-medium">{{ $t('Symbol') }}</label><input id="c-emoji" v-model="draft.emoji" maxlength="8" :class="inputClass" /></div>
        <div class="min-w-40 flex-1"><label for="c-name" class="mb-1 block text-xs font-medium">{{ $t('Neue Küche') }}</label><input id="c-name" v-model="draft.name" required :class="inputClass" /></div>
        <div class="w-24"><label for="c-hue" class="mb-1 block text-xs font-medium">{{ $t('Farbton') }}</label><input id="c-hue" v-model.number="draft.hue" type="number" min="0" max="360" :class="inputClass" /></div>
        <AppButton type="submit">{{ $t('Hinzufügen') }}</AppButton>
        <AlertMessage v-if="draftError" variant="danger" class="w-full">{{ draftError }}</AlertMessage>
      </form>
      <p class="text-xs text-text-muted">{{ $t('Küchen, die noch Restaurants zugeordnet sind, lassen sich nicht löschen.') }}</p>
    </section>

    <section class="space-y-3" aria-labelledby="categories-heading">
      <h2 id="categories-heading" class="text-lg font-bold text-secondary">{{ $t('Menügänge') }}</h2>
      <ul class="divide-y divide-divider rounded-2xl border border-border bg-surface shadow-card">
        <li v-for="c in categories" :key="c.id" class="flex flex-wrap items-center gap-2 px-4 py-3">
          <input v-model="c.name" :aria-label="$t('Bezeichnung {id}', { id: c.id })" required class="min-w-40 flex-1 rounded-lg border border-border-strong bg-background px-2 py-1" />
          <label class="flex items-center gap-1 text-xs text-text-muted">{{ $t('Reihenfolge') }} <input v-model.number="c.sortOrder" type="number" min="0" class="w-16 rounded-lg border border-border-strong bg-background px-2 py-1 text-sm text-text-primary" /></label>
          <AppButton size="sm" variant="secondary" @click="saveCategory(c)">{{ $t('Speichern') }}</AppButton>
        </li>
      </ul>
      <p class="text-xs text-text-muted">{{ $t('Die vier Gänge sind fest, weil der Menügenerator sie kennt. Du kannst sie umbenennen und sortieren.') }}</p>
    </section>
  </div>
</template>
