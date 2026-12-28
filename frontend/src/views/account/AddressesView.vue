<script setup lang="ts">
import { t } from '@/i18n'
import { Pencil, Star, Trash2 } from '@lucide/vue'
import { onMounted, reactive, ref } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'
import { createAddress, deleteAddress, listAddresses, updateAddress, type SavedAddress } from '@/services/addressApi'
import { apiErrorMessage } from '@/utils/errors'
import { inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'
import { useConfirm } from '@/composables/useConfirm'

const { show } = useToast()
const { confirm } = useConfirm()
const addresses = ref<SavedAddress[]>([])
const loading = ref(true)
const error = ref('')
const editingId = ref<number | null>(null)
const form = reactive({ label: '', street: '', zipCode: '', city: '', isDefault: false })
const formError = ref('')
const open = ref(false)

async function load() {
  try {
    addresses.value = await listAddresses()
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
}

function startNew() {
  editingId.value = null
  Object.assign(form, { label: '', street: '', zipCode: '', city: '', isDefault: addresses.value.length === 0 })
  formError.value = ''
  open.value = true
}

function startEdit(a: SavedAddress) {
  editingId.value = a.id
  Object.assign(form, { label: a.label, street: a.street, zipCode: a.zipCode, city: a.city, isDefault: a.isDefault })
  formError.value = ''
  open.value = true
}

async function save() {
  formError.value = ''
  try {
    if (editingId.value === null) await createAddress({ ...form })
    else await updateAddress(editingId.value, { ...form })
    open.value = false
    show(t('Adresse gespeichert'))
    await load()
  } catch (e) {
    formError.value = apiErrorMessage(e)
  }
}

async function makeDefault(a: SavedAddress) {
  try {
    await updateAddress(a.id, { ...a, isDefault: true })
    await load()
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

async function remove(a: SavedAddress) {
  if (!(await confirm({ title: t('Adresse löschen?'), message: `„${a.street}“ wird aus deinen Adressen entfernt.`, confirmLabel: t('Adresse löschen'), danger: true }))) return
  try {
    await deleteAddress(a.id)
    show(t('Adresse gelöscht'))
    await load()
  } catch (e) {
    show(apiErrorMessage(e))
  }
}

onMounted(load)
</script>

<template>
  <section class="space-y-4" aria-labelledby="addr-heading">
    <div class="flex items-center justify-between">
      <h2 id="addr-heading" class="text-lg font-bold text-secondary">{{ $t('Lieferadressen') }}</h2>
      <AppButton size="sm" @click="startNew">{{ $t('Adresse hinzufügen') }}</AppButton>
    </div>

    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade Adressen …')" />
    <EmptyState v-else-if="!addresses.length && !open" :title="$t('Noch keine Adresse')" :text="$t('Gespeicherte Adressen füllen die Kasse automatisch aus.')" />

    <ul class="grid gap-3 sm:grid-cols-2">
      <li v-for="a in addresses" :key="a.id" class="rounded-2xl border bg-surface p-4 shadow-card" :class="a.isDefault ? 'border-primary' : 'border-border'">
        <p class="flex items-center gap-2 font-bold text-secondary">
          {{ a.label || $t('Adresse') }}
          <span v-if="a.isDefault" class="rounded-full bg-primary-light px-2 py-0.5 text-xs text-cta">{{ $t('Standard') }}</span>
        </p>
        <p class="text-sm text-text-secondary">{{ a.street }}<br />{{ a.zipCode }} {{ a.city }}</p>
        <div class="mt-3 flex gap-1">
          <button v-if="!a.isDefault" type="button" class="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs text-text-secondary hover:bg-surface-2" @click="makeDefault(a)"><Star class="size-3.5" /> {{ $t('Als Standard') }}</button>
          <button type="button" class="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs text-text-secondary hover:bg-surface-2" :aria-label="$t('{street} bearbeiten', { street: a.street })" @click="startEdit(a)"><Pencil class="size-3.5" /> {{ $t('Bearbeiten') }}</button>
          <button type="button" class="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs text-text-secondary hover:bg-surface-2 hover:text-danger" :aria-label="$t('{street} löschen', { street: a.street })" @click="remove(a)"><Trash2 class="size-3.5" /> {{ $t('Löschen') }}</button>
        </div>
      </li>
    </ul>

    <form v-if="open" class="max-w-md space-y-3 rounded-2xl border border-border bg-surface p-5 shadow-card" @submit.prevent="save">
      <h3 class="font-bold text-secondary">{{ editingId === null ? $t('Neue Adresse') : $t('Adresse bearbeiten') }}</h3>
      <p class="text-sm text-text-secondary"><span class="text-danger" aria-hidden="true">*</span> {{ $t('Pflichtfeld') }}</p>
      <div>
        <label for="a-label" class="mb-1 block text-sm font-medium">{{ $t('Bezeichnung (optional)') }}</label>
        <input id="a-label" v-model="form.label" maxlength="40" :placeholder="$t('z. B. Zuhause')" :class="inputClass" />
      </div>
      <div>
        <label for="a-street" class="mb-1 block text-sm font-medium">{{ $t('Straße und Hausnummer') }}<span class="text-danger" aria-hidden="true"> *</span></label>
        <input id="a-street" v-model="form.street" required :class="inputClass" />
      </div>
      <div class="grid grid-cols-3 gap-3">
        <div>
          <label for="a-zip" class="mb-1 block text-sm font-medium">{{ $t('PLZ') }}<span class="text-danger" aria-hidden="true"> *</span></label>
          <input id="a-zip" v-model="form.zipCode" required inputmode="numeric" maxlength="5" :class="inputClass" />
        </div>
        <div class="col-span-2">
          <label for="a-city" class="mb-1 block text-sm font-medium">{{ $t('Ort') }}<span class="text-danger" aria-hidden="true"> *</span></label>
          <input id="a-city" v-model="form.city" required :class="inputClass" />
        </div>
      </div>
      <label class="flex items-center gap-2 text-sm"><input v-model="form.isDefault" type="checkbox" class="size-4 accent-primary" /> {{ $t('Als Standardadresse verwenden') }}</label>
      <AlertMessage v-if="formError" variant="danger">{{ formError }}</AlertMessage>
      <div class="flex gap-2">
        <AppButton type="submit">{{ $t('Speichern') }}</AppButton>
        <AppButton variant="outline" @click="open = false">{{ $t('Abbrechen') }}</AppButton>
      </div>
    </form>
  </section>
</template>
