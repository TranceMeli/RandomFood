import { api } from './api'

export interface SavedAddress {
  id: number
  label: string
  street: string
  zipCode: string
  city: string
  note: string
  isDefault: boolean
}

interface ApiAddress {
  id: number
  label: string
  street: string
  zip_code: string
  city: string
  note: string
  is_default: boolean
}

const toAddress = (a: ApiAddress): SavedAddress => ({
  id: a.id,
  label: a.label,
  street: a.street,
  zipCode: a.zip_code,
  city: a.city,
  note: a.note,
  isDefault: a.is_default,
})

export async function listAddresses(): Promise<SavedAddress[]> {
  return (await api.get<ApiAddress[]>('/addresses/')).data.map(toAddress)
}

export interface AddressInput {
  street: string
  zipCode: string
  city: string
  label?: string
  note?: string
  isDefault?: boolean
}

const body = (a: AddressInput) => ({
  street: a.street,
  zip_code: a.zipCode,
  city: a.city,
  label: a.label ?? '',
  note: a.note ?? '',
  is_default: a.isDefault ?? false,
})

export async function createAddress(a: AddressInput): Promise<SavedAddress> {
  return toAddress((await api.post<ApiAddress>('/addresses/', body(a))).data)
}

export async function updateAddress(id: number, a: AddressInput): Promise<SavedAddress> {
  return toAddress((await api.patch<ApiAddress>(`/addresses/${id}/`, body(a))).data)
}

export async function deleteAddress(id: number): Promise<void> {
  await api.delete(`/addresses/${id}/`)
}
