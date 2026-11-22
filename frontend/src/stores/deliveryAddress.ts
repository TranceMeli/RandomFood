import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { listAddresses } from '@/services/addressApi'

const KEY = 'randomfood:delivery-address'

export interface DeliveryAddress {
  street: string
  zip: string
  city: string
}

const load = (): DeliveryAddress | null => {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Partial<DeliveryAddress> | null
    return parsed && parsed.street && parsed.zip && parsed.city ? { street: parsed.street, zip: parsed.zip, city: parsed.city } : null
  } catch {
    return null
  }
}

/**
 * Aktuelle Lieferadresse (sichtbar in der Kopfzeile). Gäste speichern sie im Browser; angemeldete Nutzer
 * übernehmen ihre Standardadresse, solange sie noch keine gewählt haben.
 */
export const useDeliveryAddressStore = defineStore('deliveryAddress', () => {
  const address = ref<DeliveryAddress | null>(load())
  const label = computed(() => (address.value ? `${address.value.street}, ${address.value.zip} ${address.value.city}` : ''))

  function set(next: DeliveryAddress | null): void {
    address.value = next
    try {
      if (next) localStorage.setItem(KEY, JSON.stringify(next))
      else localStorage.removeItem(KEY)
    } catch {
      // Speicher nicht verfügbar: Die Adresse gilt nur für diese Sitzung.
    }
  }

  /** Nach dem Login: Standardadresse des Kontos übernehmen, falls noch keine Adresse gewählt ist. */
  async function adoptDefault(): Promise<void> {
    if (address.value) return
    try {
      const saved = await listAddresses()
      const pick = saved.find((a) => a.isDefault) ?? saved[0]
      if (pick) set({ street: pick.street, zip: pick.zipCode, city: pick.city })
    } catch {
      // Gespeicherte Adressen sind optional.
    }
  }

  return { address, label, set, adoptDefault }
})
