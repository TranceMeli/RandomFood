<script setup lang="ts">
import { t } from '@/i18n'
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import { useToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage } from '@/utils/errors'
import { inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'

const auth = useAuthStore()
const router = useRouter()
const { show } = useToast()

const form = reactive({
  first_name: auth.user?.first_name ?? '',
  last_name: auth.user?.last_name ?? '',
  phone: auth.user?.phone ?? '',
})
const error = ref('')
const busy = ref(false)

async function save() {
  error.value = ''
  busy.value = true
  try {
    await auth.updateProfile({ ...form })
    show(t('Profil gespeichert'))
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    busy.value = false
  }
}

async function logout() {
  await auth.logout()
  await router.push('/')
}
</script>

<template>
  <form class="max-w-md space-y-4 rounded-2xl border border-border bg-surface p-5 shadow-card" @submit.prevent="save">
    <div>
      <label for="first_name" class="mb-1 block text-sm font-medium">{{ $t('Vorname') }}</label>
      <input id="first_name" v-model="form.first_name" autocomplete="given-name" :class="inputClass" />
    </div>
    <div>
      <label for="last_name" class="mb-1 block text-sm font-medium">{{ $t('Nachname') }}</label>
      <input id="last_name" v-model="form.last_name" autocomplete="family-name" :class="inputClass" />
    </div>
    <div>
      <label for="phone" class="mb-1 block text-sm font-medium">{{ $t('Telefon') }}</label>
      <input id="phone" v-model="form.phone" type="tel" autocomplete="tel" :class="inputClass" />
    </div>
    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <div class="flex gap-2">
      <AppButton type="submit" :disabled="busy">{{ $t('Speichern') }}</AppButton>
      <AppButton variant="outline" @click="logout">{{ $t('Abmelden') }}</AppButton>
    </div>
  </form>
</template>
