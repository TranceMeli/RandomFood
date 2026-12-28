<script setup lang="ts">
import { t } from '@/i18n'
import { onMounted, ref, watch } from 'vue'
import { useToast } from '@/composables/useToast'
import { listUsers, updateUser, type ManagedUser } from '@/services/manageApi'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage } from '@/utils/errors'
import { ROLE_LABELS } from '@/utils/labels'
import { inputClass } from '@/utils/ui'
import AlertMessage from '@/components/common/AlertMessage.vue'
import LoadingBlock from '@/components/common/LoadingBlock.vue'

const auth = useAuthStore()
const { show } = useToast()
const users = ref<ManagedUser[]>([])
const q = ref('')
const role = ref('')
const loading = ref(true)
const error = ref('')
let timer: ReturnType<typeof setTimeout> | undefined

async function load() {
  try {
    users.value = await listUsers({ q: q.value || undefined, role: role.value || undefined })
    error.value = ''
  } catch (e) {
    error.value = apiErrorMessage(e)
  } finally {
    loading.value = false
  }
}

async function change(u: ManagedUser, patch: { role?: ManagedUser['role']; isActive?: boolean }) {
  try {
    const updated = await updateUser(u.id, patch)
    users.value = users.value.map((x) => (x.id === u.id ? updated : x))
    show(t('{name} aktualisiert', { name: u.username }))
  } catch (e) {
    show(apiErrorMessage(e))
    await load()
  }
}

watch([q, role], () => {
  clearTimeout(timer)
  timer = setTimeout(load, 250)
})
onMounted(load)
</script>

<template>
  <section class="space-y-4" aria-labelledby="users-heading">
    <h2 id="users-heading" class="text-lg font-bold text-secondary">{{ $t('Benutzer') }}</h2>
    <div class="flex flex-wrap gap-2">
      <label class="sr-only" for="user-search">{{ $t('Benutzer suchen') }}</label>
      <input id="user-search" v-model="q" type="search" :placeholder="$t('Name oder E-Mail')" :class="[inputClass, 'max-w-xs']" />
      <label class="sr-only" for="user-role">{{ $t('Rolle') }}</label>
      <select id="user-role" v-model="role" :class="[inputClass, 'w-auto']">
        <option value="">{{ $t('Alle Rollen') }}</option>
        <option v-for="(label, r) in ROLE_LABELS" :key="r" :value="r">{{ $t(label) }}</option>
      </select>
    </div>

    <AlertMessage v-if="error" variant="danger">{{ error }}</AlertMessage>
    <LoadingBlock v-else-if="loading" :label="$t('Lade Benutzer …')" />
    <div v-else class="overflow-x-auto rounded-2xl border border-border bg-surface shadow-card">
      <table class="w-full text-left text-sm" data-testid="users-table">
        <thead class="border-b border-border text-xs uppercase tracking-wide text-text-muted">
          <tr><th class="px-4 py-2">{{ $t('Benutzer') }}</th><th class="px-4 py-2">{{ $t('E-Mail') }}</th><th class="px-4 py-2">{{ $t('Rolle') }}</th><th class="px-4 py-2">{{ $t('Konto') }}</th></tr>
        </thead>
        <tbody class="divide-y divide-divider">
          <tr v-for="u in users" :key="u.id" :class="u.isActive ? '' : 'bg-surface-2/60 text-text-muted'">
            <td class="px-4 py-2 font-semibold">{{ u.username }}<span v-if="u.id === auth.user?.id" class="ml-1 text-xs font-normal text-text-muted">{{ $t('(du)') }}</span></td>
            <td class="px-4 py-2">{{ u.email }}</td>
            <td class="px-4 py-2">
              <select :value="u.role" :disabled="u.id === auth.user?.id" :aria-label="$t('Rolle von {username}', { username: u.username })" class="rounded-lg border border-border-strong bg-background px-2 py-1" @change="change(u, { role: ($event.target as HTMLSelectElement).value as ManagedUser['role'] })">
                <option v-for="(label, r) in ROLE_LABELS" :key="r" :value="r">{{ $t(label) }}</option>
              </select>
            </td>
            <td class="px-4 py-2">
              <button
                type="button"
                class="rounded-full border px-3 py-1 text-xs font-semibold disabled:opacity-40"
                :class="u.isActive ? 'border-border text-text-secondary hover:bg-surface-2' : 'border-success text-success'"
                :disabled="u.id === auth.user?.id"
                @click="change(u, { isActive: !u.isActive })"
              >
                {{ u.isActive ? $t('Sperren') : $t('Entsperren') }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
