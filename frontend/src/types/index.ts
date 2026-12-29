export type CourseType = 'starter' | 'soup' | 'main' | 'dessert'
export type DishDiet = 'omnivore' | 'vegetarian' | 'vegan'
export type DietFilter = 'all' | 'vegetarian' | 'vegan'
export type AllergenId =
  | 'gluten'
  | 'milk'
  | 'egg'
  | 'nuts'
  | 'fish'
  | 'shellfish'
  | 'soy'
  | 'sesame'
  | 'celery'

export interface Cuisine {
  id: string
  name: string
  emoji: string
  hue: number
}

export interface DishOption {
  id: string
  name: string
  /** Aufschlag auf den Gerichtpreis. */
  price: number
  isDefault?: boolean
}

/** Auswahlgruppe eines Gerichts: Pflicht (`required`) oder optional, Einzel- (`maxSelect` = 1) oder Mehrfachauswahl. */
export interface OptionGroup {
  id: string
  name: string
  required: boolean
  minSelect: number
  maxSelect: number
  options: DishOption[]
}

export interface Dish {
  id: string
  restaurantId: string
  name: string
  description: string
  price: number
  course: CourseType
  diet: DishDiet
  allergens: AllergenId[]
  /** `false` = Allergenangaben unvollständig: keine Allergenfreiheit behaupten. */
  allergenInfoComplete: boolean
  available: boolean
  popular?: boolean
  optionGroups: OptionGroup[]
}

export interface OpeningHours {
  days: string
  time: string
}

export interface OpeningStatus {
  /** `null` = keine Öffnungszeiten hinterlegt (als geöffnet behandeln). */
  isOpen: boolean | null
  openUntil: string | null
  nextOpen: string | null
}

export interface Restaurant {
  id: string
  name: string
  description: string
  cuisineIds: string[]
  address: string
  phone: string
  /** Standort für die Kartenansicht; `null` = nur in der Liste. */
  latitude: number | null
  longitude: number | null
  status: OpeningStatus
  rating: number
  reviewCount: number
  deliveryFee: number
  etaMin: number
  etaMax: number
  minOrder: number
  hours: OpeningHours[]
  hue: number
  emoji: string
}

export interface CartLineComponent {
  course: CourseType
  name: string
  price: number
  /** Gericht-ID (für „Nochmal bestellen“). */
  dishId?: string
  /** Standardauswahl bei Pflichtgruppen, z. B. „Klein (26 cm)“. */
  choice?: string
}

export interface CartLine {
  key: string
  restaurantId: string
  kind: 'dish' | 'menu'
  name: string
  /** Nur Anzeigepreis; verbindlich ist der Preis, den der Server berechnet. */
  unitPrice: number
  quantity: number
  /** Gericht-ID (kind = dish). */
  dishId?: string
  optionIds: string[]
  optionNames: string[]
  /** Wunsch an die Küche, z. B. „ohne Zwiebeln“. */
  note: string
  /** Gericht-IDs eines Menüs (kind = menu). */
  menuDishIds?: string[]
  components?: CartLineComponent[]
}

export type OrderStatus =
  | 'pending'
  | 'confirmed'
  | 'preparing'
  | 'ready'
  | 'on_the_way'
  | 'delivered'
  | 'cancelled'

export type PaymentMethod = 'card' | 'paypal' | 'cash'

export interface DeliveryDetails {
  name: string
  email: string
  phone: string
  street: string
  zip: string
  city: string
  note: string
  payment: PaymentMethod
  tip: number
  /** ISO-Zeitpunkt der Wunschzeit; `null` = so schnell wie möglich. */
  scheduledFor: string | null
}

export interface OrderItem {
  id: number
  dishId: string | null
  kind: 'dish' | 'menu'
  name: string
  unitPrice: number
  quantity: number
  lineTotal: number
  note: string
  options: { id: string; group: string; name: string; price: number }[]
  components: CartLineComponent[]
}

export type PaymentStatus = 'pending' | 'paid' | 'failed' | 'refunded' | 'void'

export interface Order {
  /** Bestellnummer, z. B. RF-7K3QX9PD */
  id: string
  status: OrderStatus
  statusLabel: string
  createdAt: string
  /** Wunschzeit; `null` = so schnell wie möglich. */
  scheduledFor: string | null
  estimatedArrival: string
  restaurantId: string
  restaurantName: string
  restaurantPhone: string
  items: OrderItem[]
  subtotal: number
  deliveryFee: number
  tip: number
  total: number
  /** Bestellung ohne Konto (Zugriff über Link mit Schlüssel). */
  guest: boolean
  /** Nur direkt nach dem Anlegen einer Gast-Bestellung gesetzt. */
  accessToken: string | null
  delivery: { name: string; email: string; phone: string; street: string; zipCode: string; city: string; note: string }
  payment: { method: PaymentMethod; status: PaymentStatus; amount: number }
  history: { status: OrderStatus; createdAt: string }[]
  /** Statuswechsel, die der angemeldete Benutzer durchführen darf. */
  allowedNext: OrderStatus[]
  /** Gemeldetes Problem (Erstattung), falls vorhanden. */
  issue: OrderIssue | null
  canReportIssue: boolean
  canResolveIssue: boolean
}

export type IssueReason = 'missing_item' | 'wrong_item' | 'late' | 'quality' | 'other'
export type IssueStatus = 'open' | 'approved' | 'rejected'

export interface OrderIssue {
  reason: IssueReason
  /** IDs der gemeldeten Positionen (`OrderItem.id`). */
  items: number[]
  message: string
  status: IssueStatus
  refundAmount: number
  /** Vorschlag: Summe der gemeldeten Positionen. */
  suggestedRefund: number
  resolutionNote: string
  createdAt: string
  resolvedAt: string | null
}

export interface Catalog {
  restaurants: Restaurant[]
  dishes: Dish[]
}

export interface User {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  phone: string
  role: 'customer' | 'restaurant' | 'admin'
}
