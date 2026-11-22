<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import { useAuthStore } from '@/stores/auth'
import { useOrdersStore } from '@/stores/orders'
import { apiErrorMessage } from '@/utils/errors'
import AlertMessage from '@/components/common/AlertMessage.vue'

const auth = useAuthStore()
const orders = useOrdersStore()
const route = useRoute()
const router = useRouter()

const mode = ref<'login' | 'register'>(route.query.mode === 'register' ? 'register' : 'login')
const identifier = ref('')
const username = ref('')
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    if (mode.value === 'login') await auth.login(identifier.value.trim(), password.value)
    else await auth.register({ username: username.value.trim(), email: email.value.trim(), password: password.value })
    let target = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : '/'
    // Aus einer Gast-Bestellung heraus: Bestellung dem neuen Konto zuordnen.
    const claim = typeof route.query.claim === 'string' ? route.query.claim : ''
    if (claim) {
      try {
        await orders.claim(claim)
        target = `/orders/${claim}`
      } catch {
        // Schlüssel fehlt oder Bestellung gehört schon jemandem: Login war trotzdem erfolgreich.
      }
    }
    await router.push(target)
  } catch (e) {
    error.value = apiErrorMessage(e, { unauthorized: 'Benutzername/E-Mail oder Passwort ist falsch.' })
  } finally {
    busy.value = false
  }
}

const input = 'w-full rounded-xl border border-border-strong bg-background px-3.5 py-2.5 text-sm outline-none focus:border-primary'
const tab = (active: boolean) => [
  'flex-1 rounded-full px-4 py-2 text-sm font-semibold transition-colors',
  active ? 'bg-cta text-white' : 'text-text-secondary hover:bg-surface-2',
]
</script>

<template>
  <div class="mx-auto max-w-md space-y-5 rounded-2xl border border-border bg-surface p-6 shadow-card">
    <h1 class="sr-only">{{ mode === 'login' ? $t('Anmelden') : $t('Konto erstellen') }}</h1>
    <div class="flex gap-1 rounded-full bg-surface-2 p-1" role="tablist">
      <button type="button" role="tab" :aria-selected="mode === 'login'" :class="tab(mode === 'login')" @click="mode = 'login'">{{ $t('Anmelden') }}</button>
      <button type="button" role="tab" :aria-selected="mode === 'register'" :class="tab(mode === 'register')" @click="mode = 'register'">{{ $t('Registrieren') }}</button>
    </div>

    <form class="space-y-4" @submit.prevent="submit">
      <template v-if="mode === 'login'">
        <div>
          <label for="identifier" class="mb-1 block text-sm font-medium">{{ $t('Benutzername oder E-Mail') }}<span class="text-danger" aria-hidden="true"> *</span></label>
          <input id="identifier" v-model="identifier" required autocomplete="username" :class="input" />
        </div>
      </template>
      <template v-else>
        <div>
          <label for="username" class="mb-1 block text-sm font-medium">{{ $t('Benutzername') }}<span class="text-danger" aria-hidden="true"> *</span></label>
          <input id="username" v-model="username" required autocomplete="username" :class="input" />
        </div>
        <div>
          <label for="email" class="mb-1 block text-sm font-medium">{{ $t('E-Mail') }}<span class="text-danger" aria-hidden="true"> *</span></label>
          <input id="email" v-model="email" type="email" required autocomplete="email" :class="input" />
        </div>
      </template>
      <div>
        <label for="password" class="mb-1 block text-sm font-medium">{{ $t('Passwort') }}<span class="text-danger" aria-hidden="true"> *</span></label>
        <input
          id="password"
          v-model="password"
          type="password"
          required
          :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
          :minlength="mode === 'register' ? 8 : undefined"
          :class="input"
        />
        <p v-if="mode === 'register'" class="mt-1 text-xs text-text-muted">{{ $t('Mindestens 8 Zeichen, nicht nur Ziffern.') }}</p>
      </div>

      <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
      <AppButton type="submit" size="lg" class="w-full" :disabled="busy">
        {{ busy ? $t('Bitte warten …') : mode === 'login' ? $t('Anmelden') : $t('Konto erstellen') }}
      </AppButton>
    </form>
  </div>
</template>
