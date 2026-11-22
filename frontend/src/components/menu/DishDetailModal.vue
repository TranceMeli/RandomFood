<script setup lang="ts">
import { Heart, Info } from '@lucide/vue'
import { computed, nextTick, reactive, ref } from 'vue'
import AppButton from '@/components/common/AppButton.vue'
import AppModal from '@/components/common/AppModal.vue'
import DietBadge from '@/components/common/DietBadge.vue'
import PlaceholderImage from '@/components/common/PlaceholderImage.vue'
import QuantityStepper from '@/components/common/QuantityStepper.vue'
import { useAddToCart } from '@/composables/useAddToCart'
import { getRestaurant } from '@/data/catalog'
import { tc } from '@/i18n'
import { useFavoritesStore } from '@/stores/favorites'
import type { Dish, OptionGroup } from '@/types'
import { defaultSelection, dishToCartLine, selectedOptionIds, validateSelection } from '@/utils/cart'
import { formatPrice } from '@/utils/format'
import { ALLERGEN_LABELS, COURSE_EMOJI, COURSE_LABELS } from '@/utils/labels'

// Boolean-Props ohne Default werden von Vue zu `false`, daher hier explizit `true`.
const props = withDefaults(defineProps<{ dish: Dish; canOrder?: boolean }>(), { canOrder: true })
const emit = defineEmits<{ close: [] }>()

// Entspricht der Grenze im Backend (OrderItem.note); längere Anmerkungen würden dort abgelehnt.
const NOTE_MAX = 140

const favorites = useFavoritesStore()
const { addDish } = useAddToCart()
const restaurant = computed(() => getRestaurant(props.dish.restaurantId))
const selection = reactive(defaultSelection(props.dish))
const note = ref('')
const quantity = ref(1)
const attempted = ref(false)
const groupsEl = ref<HTMLElement | null>(null)

const errors = computed(() => validateSelection(props.dish, selection))
const line = computed(() => dishToCartLine(props.dish, selectedOptionIds(selection), quantity.value, note.value))
const summary = computed(() => [...line.value.optionNames.map(tc), note.value.trim() && `„${note.value.trim()}“`].filter(Boolean).join(', '))

const isChosen = (g: OptionGroup, id: string) => selection[g.id]?.includes(id) ?? false

function choose(g: OptionGroup, id: string) {
  if (g.maxSelect === 1) {
    selection[g.id] = [id] // Einzelauswahl
  } else if (isChosen(g, id)) {
    selection[g.id] = selection[g.id]!.filter((x) => x !== id)
  } else if ((selection[g.id]?.length ?? 0) < g.maxSelect) {
    selection[g.id] = [...(selection[g.id] ?? []), id]
  }
}

const clear = (g: OptionGroup) => (selection[g.id] = [])

const priceHint = (price: number) => (price > 0 ? `+ ${formatPrice(price)}` : 'inklusive')

async function add() {
  attempted.value = true
  if (Object.keys(errors.value).length) {
    await nextTick()
    groupsEl.value?.querySelector<HTMLElement>('[data-invalid="true"] input')?.focus()
    return
  }
  addDish(props.dish, selectedOptionIds(selection), quantity.value, note.value)
  emit('close')
}
</script>

<template>
  <AppModal :title="$tc(dish.name)" @close="emit('close')">
    <div class="h-48">
      <PlaceholderImage :hue="restaurant?.hue ?? 20" :emoji="COURSE_EMOJI[dish.course]" size="lg" />
    </div>
    <div class="space-y-5 p-6">
      <div>
        <div class="flex items-start justify-between gap-3">
          <h2 class="text-xl font-bold text-secondary">{{ $tc(dish.name) }}</h2>
          <button
            type="button"
            class="grid size-11 shrink-0 place-items-center text-text-muted hover:text-cta"
            :aria-label="favorites.isFavorite(dish.id) ? $t('Aus Favoriten entfernen') : $t('Zu Favoriten hinzufügen')"
            :aria-pressed="favorites.isFavorite(dish.id)"
            @click="favorites.toggle(dish.id)"
          >
            <Heart class="size-6" :class="favorites.isFavorite(dish.id) ? 'fill-cta text-cta' : ''" aria-hidden="true" />
          </button>
        </div>
        <p class="text-sm text-text-muted">{{ restaurant?.name }} · {{ $t(COURSE_LABELS[dish.course]) }}</p>
        <div class="mt-2 flex flex-wrap items-center gap-2">
          <span class="text-lg font-bold text-text-primary">{{ dish.optionGroups.some((g) => g.options.some((o) => o.price > 0)) ? 'ab ' : '' }}{{ formatPrice(dish.price) }}</span>
          <DietBadge :diet="dish.diet" />
        </div>
        <p class="mt-3 text-base text-text-secondary">{{ $tc(dish.description) }}</p>
      </div>

      <section aria-labelledby="allergens-heading">
        <h3 id="allergens-heading" class="text-sm font-bold text-secondary">{{ $t('Allergene') }}</h3>
        <p v-if="dish.allergens.length" class="mt-1 flex flex-wrap gap-1.5">
          <span v-for="a in dish.allergens" :key="a" class="rounded-full bg-surface-2 px-2.5 py-0.5 text-xs font-medium text-text-secondary">
            {{ $t(ALLERGEN_LABELS[a]) }}
          </span>
        </p>
        <p v-if="!dish.allergenInfoComplete" class="mt-1 text-sm font-medium text-warning">
          {{ $t('Allergenangaben unvollständig. Bitte frage beim Restaurant nach.') }}
        </p>
        <p v-else-if="!dish.allergens.length" class="mt-1 text-sm text-text-secondary">{{ $t('Keine Allergene hinterlegt.') }}</p>
        <p class="mt-2 flex gap-1.5 text-xs text-text-muted">
          <Info class="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
          {{ $t('Angaben aus Testdaten, ohne Gewähr. Wir können keine Allergenfreiheit garantieren.') }}
        </p>
      </section>

      <div v-if="canOrder" ref="groupsEl" class="space-y-5">
        <fieldset v-for="g in dish.optionGroups" :key="g.id" :data-invalid="attempted && !!errors[g.id]" class="space-y-1">
          <legend class="flex w-full items-center justify-between gap-2 text-base font-semibold text-secondary">
            {{ $tc(g.name) }}
            <span
              class="rounded-full px-2.5 py-0.5 text-xs font-semibold"
              :class="g.required ? 'bg-primary-light text-cta-hover' : 'bg-surface-2 text-text-secondary'"
            >
              {{ g.required ? $t('Pflicht') : g.maxSelect > 1 ? $t('Optional, bis zu {maxSelect}', { maxSelect: g.maxSelect }) : $t('Optional') }}
            </span>
          </legend>

          <div class="overflow-hidden rounded-xl border border-border-strong">
            <label
              v-if="!g.required && g.maxSelect === 1"
              class="flex min-h-11 cursor-pointer items-center gap-3 border-b border-divider px-3 py-2 has-[:checked]:bg-primary-light"
            >
              <input type="radio" :name="`group-${g.id}`" class="size-5 accent-primary" :checked="!selection[g.id]?.length" @change="clear(g)" />
              <span class="flex-1 text-base">{{ $t('Keine') }}</span>
            </label>
            <label
              v-for="o in g.options"
              :key="o.id"
              class="flex min-h-11 cursor-pointer items-center gap-3 border-b border-divider px-3 py-2 last:border-b-0 has-[:checked]:bg-primary-light has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-60"
            >
              <input
                v-if="g.maxSelect === 1"
                type="radio"
                :name="`group-${g.id}`"
                class="size-5 accent-primary"
                :checked="isChosen(g, o.id)"
                @change="choose(g, o.id)"
              />
              <input
                v-else
                type="checkbox"
                class="size-5 accent-primary"
                :checked="isChosen(g, o.id)"
                :disabled="!isChosen(g, o.id) && (selection[g.id]?.length ?? 0) >= g.maxSelect"
                @change="choose(g, o.id)"
              />
              <span class="flex-1 text-base">{{ $tc(o.name) }}</span>
              <span class="text-sm" :class="o.price > 0 ? 'font-semibold text-text-primary' : 'text-text-secondary'">
                {{ priceHint(o.price) }}
              </span>
            </label>
          </div>
          <p v-if="attempted && errors[g.id]" class="flex items-start gap-1 text-sm text-danger" role="alert">{{ errors[g.id] }}</p>
        </fieldset>

        <div>
          <label for="dish-note" class="mb-1 block text-base font-semibold text-secondary">{{ $t('Anmerkung') }} <span class="text-sm font-normal text-text-secondary">{{ $t('(optional)') }}</span></label>
          <textarea
            id="dish-note"
            v-model="note"
            rows="2"
            :maxlength="NOTE_MAX"
            :placeholder="$t('z. B. ohne Zwiebeln')"
            class="w-full rounded-xl border border-border-strong bg-background px-3.5 py-2.5 text-base outline-none focus:border-cta"
          />
          <p class="mt-1 flex justify-between text-sm text-text-secondary">
            <span>{{ $t('Das Restaurant entscheidet, ob es den Wunsch erfüllen kann.') }}</span>
            <span aria-live="polite">{{ note.length }}/{{ NOTE_MAX }}</span>
          </p>
        </div>

        <p v-if="summary" class="rounded-xl bg-background px-3 py-2 text-sm text-text-secondary">
          <span class="font-semibold text-text-primary">{{ $t('Deine Auswahl:') }}</span> {{ summary }}
        </p>

        <div class="flex items-center justify-between gap-3 border-t border-divider pt-4">
          <QuantityStepper v-model="quantity" :min="1" :label="$t('Menge')" />
          <AppButton :disabled="!dish.available" @click="add">
            {{ dish.available ? $t('Hinzufügen · {quantity}', { quantity: formatPrice(line.unitPrice * quantity) }) : $t('Nicht verfügbar') }}
          </AppButton>
        </div>
      </div>
    </div>
  </AppModal>
</template>
