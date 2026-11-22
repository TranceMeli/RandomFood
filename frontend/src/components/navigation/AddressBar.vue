<script setup lang="ts">
import { t } from '@/i18n'
import { ChevronDown, MapPin } from '@lucide/vue'
import { reactive, ref } from 'vue'
import AlertMessage from '@/components/common/AlertMessage.vue'
import AppButton from '@/components/common/AppButton.vue'
import AppModal from '@/components/common/AppModal.vue'
import { useToast } from '@/composables/useToast'
import { listAddresses, type SavedAddress } from '@/services/addressApi'
import { useAuthStore } from '@/stores/auth'
import { useDeliveryAddressStore } from '@/stores/deliveryAddress'
import { inputClass } from '@/utils/ui'

/** Aktuelle Lieferadresse, immer sichtbar und jederzeit änderbar. Sie füllt später die Kasse vor. */
const store = useDeliveryAddressStore()
const auth = useAuthStore()
const { show } = useToast()

const open = ref(false)
const saved = ref<SavedAddress[]>([])
const form = reactive({ street: '', zip: '', city: '' })
const error = ref('')

async function show_() {
  Object.assign(form, store.address ?? { street: '', zip: '', city: '' })
  error.value = ''
  open.value = true
  if (auth.isLoggedIn) {
    try {
      saved.value = await listAddresses()
    } catch {
      saved.value = []
    }
  }
}

function pick(a: SavedAddress) {
  Object.assign(form, { street: a.street, zip: a.zipCode, city: a.city })
}

function save() {
  if (!form.street.trim() || !/^\d{5}$/.test(form.zip) || !form.city.trim()) {
    error.value = t('Bitte gib Straße mit Hausnummer, eine 5-stellige PLZ und den Ort an.')
    return
  }
  store.set({ street: form.street.trim(), zip: form.zip, city: form.city.trim() })
  open.value = false
  show(t('Lieferadresse gespeichert'))
}

function remove() {
  store.set(null)
  open.value = false
}
</script>

<template>
  <div class="border-t border-divider bg-surface-2/60">
    <div class="mx-auto flex max-w-6xl items-center px-4">
      <button
        type="button"
        class="flex min-h-11 min-w-0 items-center gap-2 text-sm text-text-primary hover:text-cta"
        :aria-label="store.address ? $t('Lieferadresse ändern, aktuell {label}', { label: store.label }) : $t('Lieferadresse festlegen')"
        data-testid="address-button"
        @click="show_"
      >
        <MapPin class="size-4 shrink-0 text-cta" aria-hidden="true" />
        <span class="shrink-0 text-text-secondary">{{ $t('Liefern an:') }}</span>
        <span class="truncate font-semibold" data-testid="address-label">{{ store.address ? store.label : $t('Adresse wählen') }}</span>
        <ChevronDown class="size-4 shrink-0 text-text-secondary" aria-hidden="true" />
      </button>
    </div>
  </div>

  <AppModal v-if="open" :title="$t('Lieferadresse')" @close="open = false">
    <form class="space-y-4 px-6 pb-6 pt-14" novalidate @submit.prevent="save">
      <h2 class="text-xl font-bold text-secondary">{{ $t('Lieferadresse') }}</h2>
      <div v-if="saved.length" class="space-y-2">
        <p class="text-sm font-medium">{{ $t('Gespeicherte Adressen') }}</p>
        <button
          v-for="a in saved"
          :key="a.id"
          type="button"
          class="flex min-h-11 w-full items-center rounded-xl border border-border-strong px-3 py-2 text-left text-sm hover:bg-surface-2"
          @click="pick(a)"
        >
          {{ a.label ? `${a.label}: ` : '' }}{{ a.street }}, {{ a.zipCode }} {{ a.city }}
        </button>
      </div>
      <div>
        <label for="addr-street" class="mb-1 block text-sm font-medium">{{ $t('Straße und Hausnummer') }}</label>
        <input id="addr-street" v-model="form.street" autocomplete="street-address" :class="inputClass" />
      </div>
      <div class="grid grid-cols-3 gap-3">
        <div>
          <label for="addr-zip" class="mb-1 block text-sm font-medium">{{ $t('PLZ') }}</label>
          <input id="addr-zip" v-model="form.zip" inputmode="numeric" maxlength="5" autocomplete="postal-code" :class="inputClass" />
        </div>
        <div class="col-span-2">
          <label for="addr-city" class="mb-1 block text-sm font-medium">{{ $t('Ort') }}</label>
          <input id="addr-city" v-model="form.city" autocomplete="address-level2" :class="inputClass" />
        </div>
      </div>
      <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
      <div class="flex flex-wrap gap-2">
        <AppButton type="submit">{{ $t('Übernehmen') }}</AppButton>
        <AppButton v-if="store.address" variant="ghost" @click="remove">{{ $t('Adresse entfernen') }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
