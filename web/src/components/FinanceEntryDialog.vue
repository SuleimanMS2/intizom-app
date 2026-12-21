<script setup lang="ts">
/** Kirim yoki chiqim qo'shish / tahrirlash oynasi */
import { Check, LoaderCircle, Pencil, Plus, Trash2, X } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { FinanceEntry, FinanceKind, HabitColor } from '@/api/types'
import BaseModal from '@/components/BaseModal.vue'
import { addDays, todayISO } from '@/lib/date'
import { categoryName, fmtMoney, parseAmount } from '@/lib/finance'
import { COLOR_KEYS, colorOf } from '@/lib/habits'
import { useFinance } from '@/stores/finance'
import { useUi } from '@/stores/ui'

const props = defineProps<{
  open: boolean
  entry: FinanceEntry | null
  kind: FinanceKind
  date: string
}>()
const emit = defineEmits<{
  close: []
  saved: [entry: FinanceEntry, isNew: boolean]
  deleted: [entry: FinanceEntry]
}>()
const { t } = useI18n()
const fin = useFinance()
const ui = useUi()

const kind = ref<FinanceKind>('expense')
const amountText = ref('')
const categoryId = ref<number | null>(null)
const date = ref(todayISO())
const note = ref('')
const saving = ref(false)
const error = ref('')
const amountInput = ref<HTMLInputElement | null>(null)

const editingCats = ref(false)
const creating = ref(false)
const newName = ref('')
const newIcon = ref('🏷️')
const newColor = ref<HabitColor>('sage')
const ICONS = [
  '🏷️',
  '🍔',
  '☕',
  '🛒',
  '🏠',
  '🚗',
  '⛽',
  '🚕',
  '💡',
  '📱',
  '💊',
  '🎓',
  '👕',
  '🎁',
  '✈️',
  '🏋️',
  '🐾',
  '👶',
  '💼',
  '📈',
  '💰',
  '🏦',
  '🧾',
  '🎮',
]
const QUICK = [10_000, 50_000, 100_000, 500_000]

const amount = computed(() => parseAmount(amountText.value))
const cats = computed(() => fin.active(kind.value))
const today = todayISO()

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    error.value = ''
    editingCats.value = false
    creating.value = false
    const e = props.entry
    kind.value = e?.kind ?? props.kind
    amountText.value = e ? fmtMoney(e.amount) : ''
    categoryId.value = e?.category_id ?? null
    date.value = e?.date ?? props.date
    note.value = e?.note ?? ''
    await fin.load().catch(() => undefined)
    if (!e && categoryId.value === null) categoryId.value = cats.value[0]?.id ?? null
    await nextTick()
    amountInput.value?.focus()
  },
)

function setKind(k: FinanceKind) {
  if (k === kind.value) return
  kind.value = k
  categoryId.value = cats.value[0]?.id ?? null
  creating.value = false
}

// Yozish paytida 1 500 000 ko'rinishida guruhlanadi
function onAmountInput(e: Event) {
  const el = e.target as HTMLInputElement
  const n = parseAmount(el.value)
  amountText.value = n ? fmtMoney(n) : ''
  el.value = amountText.value
}
function addQuick(n: number) {
  amountText.value = fmtMoney(amount.value + n)
}

async function createCategory() {
  if (!newName.value.trim()) return
  try {
    const c = await fin.create({
      kind: kind.value,
      name: newName.value.trim(),
      icon: newIcon.value,
      color: newColor.value,
    })
    categoryId.value = c.id
    creating.value = false
    newName.value = ''
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function removeCategory(id: number) {
  try {
    await fin.setArchived(id, true)
    if (categoryId.value === id) categoryId.value = cats.value[0]?.id ?? null
    ui.toast(t('finance.categoryRemoved'), 'success', {
      label: t('common.undo'),
      run: () => void fin.setArchived(id, false).catch(() => undefined),
    })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function save() {
  error.value = ''
  if (!amount.value) {
    error.value = t('finance.amountReq')
    amountInput.value?.focus()
    return
  }
  saving.value = true
  const body = {
    kind: kind.value,
    amount: amount.value,
    category_id: categoryId.value,
    date: date.value,
    note: note.value.trim(),
  }
  try {
    const isNew = !props.entry
    const saved = isNew
      ? await api<FinanceEntry>('/finance/entries', { method: 'POST', body })
      : await api<FinanceEntry>(`/finance/entries/${props.entry!.id}`, {
          method: 'PATCH',
          body,
        })
    emit('saved', saved, isNew)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}

async function remove() {
  if (!props.entry) return
  saving.value = true
  try {
    await api(`/finance/entries/${props.entry.id}`, { method: 'DELETE' })
    emit('deleted', props.entry)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}

const title = computed(() =>
  props.entry ? t('finance.editEntry') : kind.value === 'income' ? t('finance.addIncome') : t('finance.addExpense'),
)
</script>

<template>
  <BaseModal :open="open" :title="title" @close="emit('close')">
    <form class="fin-dialog space-y-5" :class="kind === 'income' ? 'is-income' : 'is-expense'" @submit.prevent="save">
      <!-- Xarajat / Daromad -->
      <div class="seg" role="radiogroup" :aria-label="t('finance.category')">
        <span class="seg-pill" :class="{ right: kind === 'income' }" aria-hidden="true" />
        <button
          v-for="k in ['expense', 'income'] as const"
          :key="k"
          type="button"
          role="radio"
          :aria-checked="kind === k"
          class="seg-btn"
          :class="{ active: kind === k }"
          @click="setKind(k)"
        >
          {{ k === 'expense' ? t('finance.expense') : t('finance.income') }}
        </button>
      </div>

      <!-- Summa -->
      <div>
        <label for="fin-amount" class="sr-only">{{ t('finance.amount') }}</label>
        <div class="amount-box">
          <span class="sign">{{ kind === 'income' ? '+' : '−' }}</span>
          <input
            id="fin-amount"
            ref="amountInput"
            :value="amountText"
            inputmode="numeric"
            autocomplete="off"
            placeholder="0"
            class="amount-input"
            @input="onAmountInput"
          />
          <span class="text-sm font-bold text-muted">{{ t('finance.currency') }}</span>
        </div>
        <div class="mt-2.5 flex flex-wrap gap-1.5">
          <button v-for="q in QUICK" :key="q" type="button" class="quick" @click="addQuick(q)">+{{ fmtMoney(q) }}</button>
        </div>
      </div>

      <!-- Kategoriya -->
      <div>
        <div class="mb-2 flex items-center justify-between">
          <p class="text-sm font-semibold">{{ t('finance.category') }}</p>
          <button
            type="button"
            class="flex items-center gap-1 text-xs font-bold text-muted hover:text-ink"
            @click="editingCats = !editingCats"
          >
            <component :is="editingCats ? Check : Pencil" class="size-3.5" />
            {{ editingCats ? t('finance.doneEditing') : t('finance.editCategories') }}
          </button>
        </div>
        <TransitionGroup tag="div" name="chip" class="grid grid-cols-3 gap-2 sm:grid-cols-4">
          <div v-for="c in cats" :key="c.id" class="relative">
            <button
              type="button"
              class="cat"
              :class="{ active: categoryId === c.id, wiggle: editingCats }"
              :style="{ '--c': colorOf(c.color) }"
              :aria-pressed="categoryId === c.id"
              @click="categoryId = c.id"
            >
              <span class="text-xl leading-none">{{ c.icon }}</span>
              <span class="w-full truncate text-[11px] font-bold">{{ categoryName(c) }}</span>
            </button>
            <button
              v-if="editingCats"
              type="button"
              class="cat-x"
              :aria-label="t('finance.removeCategory', { name: categoryName(c) })"
              @click="removeCategory(c.id)"
            >
              <X class="size-3" stroke-width="3" />
            </button>
          </div>
          <button key="new" type="button" class="cat new" :class="{ active: creating }" @click="creating = !creating">
            <Plus class="size-5" />
            <span class="text-[11px] font-bold">{{ t('finance.newCategory') }}</span>
          </button>
        </TransitionGroup>

        <!-- Yangi kategoriya -->
        <div class="new-slot" :class="{ open: creating }">
          <div class="min-h-0 overflow-hidden">
            <div class="mt-3 space-y-3 rounded-2xl border border-line bg-surface-2/50 p-3.5">
              <p class="text-sm font-bold">
                {{ t('finance.newCategoryTitle') }}
              </p>
              <div class="flex gap-2">
                <span
                  class="grid size-11 shrink-0 place-items-center rounded-xl text-xl"
                  :style="{
                    background: `color-mix(in oklab, ${colorOf(newColor)} 22%, var(--surface))`,
                  }"
                  >{{ newIcon }}</span
                >
                <input
                  v-model="newName"
                  class="field"
                  maxlength="60"
                  :placeholder="t('finance.categoryNamePh')"
                  :aria-label="t('finance.categoryName')"
                  :tabindex="creating ? 0 : -1"
                  @keydown.enter.prevent="createCategory"
                />
              </div>
              <div class="flex flex-wrap gap-1" role="radiogroup" :aria-label="t('finance.icon')">
                <button
                  v-for="ic in ICONS"
                  :key="ic"
                  type="button"
                  role="radio"
                  :aria-checked="newIcon === ic"
                  class="grid size-8 place-items-center rounded-lg text-lg transition"
                  :class="newIcon === ic ? 'bg-surface shadow-soft ring-2 ring-primary' : 'hover:bg-surface'"
                  :tabindex="creating ? 0 : -1"
                  @click="newIcon = ic"
                >
                  {{ ic }}
                </button>
              </div>
              <div class="flex items-center justify-between gap-3">
                <div class="flex gap-1.5" role="radiogroup" :aria-label="t('finance.color')">
                  <button
                    v-for="col in COLOR_KEYS"
                    :key="col"
                    type="button"
                    role="radio"
                    :aria-checked="newColor === col"
                    :aria-label="t(`colors.${col}`)"
                    class="size-6 rounded-full transition"
                    :class="newColor === col ? 'scale-110 ring-2 ring-ink/40 ring-offset-2 ring-offset-surface' : ''"
                    :style="{ background: colorOf(col) }"
                    :tabindex="creating ? 0 : -1"
                    @click="newColor = col"
                  />
                </div>
                <button
                  type="button"
                  class="btn btn-soft px-3! py-2! text-sm"
                  :disabled="!newName.trim()"
                  :tabindex="creating ? 0 : -1"
                  @click="createCategory"
                >
                  {{ t('finance.create') }}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Sana va izoh -->
      <div class="grid gap-3 sm:grid-cols-[auto_1fr]">
        <div>
          <label for="fin-date" class="mb-1.5 block text-sm font-semibold">{{ t('finance.date') }}</label>
          <div class="flex gap-1.5">
            <input id="fin-date" v-model="date" type="date" class="field w-auto! min-w-0 flex-1" :max="addDays(today, 365)" required />
          </div>
          <div class="mt-1.5 flex gap-1.5">
            <button type="button" class="quick" :class="{ on: date === today }" @click="date = today">
              {{ t('common.today') }}
            </button>
            <button type="button" class="quick" :class="{ on: date === addDays(today, -1) }" @click="date = addDays(today, -1)">
              {{ t('common.yesterday') }}
            </button>
          </div>
        </div>
        <div>
          <label for="fin-note" class="mb-1.5 block text-sm font-semibold">{{ t('finance.note') }}</label>
          <input id="fin-note" v-model="note" class="field" maxlength="200" :placeholder="t('finance.notePh')" />
        </div>
      </div>

      <Transition name="fade">
        <p v-if="error" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger" role="alert">
          {{ error }}
        </p>
      </Transition>

      <!-- Enter bilan saqlash uchun -->
      <button type="submit" class="hidden" tabindex="-1" aria-hidden="true" />
    </form>

    <template #footer>
      <div class="flex items-center gap-2">
        <button
          v-if="entry"
          type="button"
          class="icon-btn text-danger"
          :aria-label="t('finance.delete')"
          :title="t('finance.delete')"
          :disabled="saving"
          @click="remove"
        >
          <Trash2 class="size-5" />
        </button>
        <button type="button" class="btn btn-ghost ml-auto" @click="emit('close')">
          {{ t('common.cancel') }}
        </button>
        <button type="button" class="btn save-btn" :class="kind === 'income' ? 'is-income' : 'is-expense'" :disabled="saving" @click="save">
          <LoaderCircle v-if="saving" class="size-5 animate-spin" />
          {{ t('finance.save') }}
        </button>
      </div>
    </template>
  </BaseModal>
</template>

<style scoped>
.fin-dialog {
  --tone: var(--fin-out);
}
.fin-dialog.is-income {
  --tone: var(--fin-in);
}

.seg {
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  padding: 0.25rem;
  border-radius: 0.9rem;
  background: var(--surface-2);
}
.seg-pill {
  position: absolute;
  inset: 0.25rem auto 0.25rem 0.25rem;
  width: calc(50% - 0.25rem);
  border-radius: 0.7rem;
  background: var(--tone);
  box-shadow: 0 6px 16px -6px color-mix(in oklab, var(--tone) 80%, transparent);
  transition:
    transform 0.4s cubic-bezier(0.3, 1.3, 0.5, 1),
    background-color 0.3s;
}
.seg-pill.right {
  transform: translateX(100%);
}
.seg-btn {
  position: relative;
  z-index: 1;
  padding: 0.6rem;
  border-radius: 0.7rem;
  font-weight: 700;
  font-size: 0.9rem;
  color: var(--muted);
  transition: color 0.25s;
}
.seg-btn.active {
  color: white;
}

.amount-box {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  border-radius: 1.25rem;
  border: 1.5px solid color-mix(in oklab, var(--tone) 35%, var(--line));
  background: color-mix(in oklab, var(--tone) 7%, var(--surface));
  padding: 0.75rem 1rem;
  transition:
    border-color 0.3s,
    background-color 0.3s,
    box-shadow 0.2s;
}
.amount-box:focus-within {
  border-color: var(--tone);
  box-shadow: 0 0 0 4px color-mix(in oklab, var(--tone) 18%, transparent);
}
.sign {
  font-size: 1.75rem;
  font-weight: 800;
  color: var(--tone);
  transition: color 0.3s;
}
.amount-input {
  min-width: 0;
  flex: 1;
  background: transparent;
  font-size: clamp(1.75rem, 7vw, 2.25rem);
  font-weight: 800;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
  outline: none;
}
.amount-input::placeholder {
  color: color-mix(in oklab, var(--muted) 50%, transparent);
}
.quick {
  border-radius: 9999px;
  border: 1px solid var(--line);
  background: var(--surface);
  padding: 0.3rem 0.7rem;
  font-size: 0.75rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--muted);
  transition: all 0.15s;
}
.quick:hover {
  color: var(--ink);
  border-color: color-mix(in oklab, var(--tone) 40%, var(--line));
}
.quick:active {
  transform: scale(0.95);
}
.quick.on {
  color: var(--ink);
  border-color: var(--tone);
  background: color-mix(in oklab, var(--tone) 10%, var(--surface));
}

.cat {
  display: flex;
  width: 100%;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
  border-radius: 1rem;
  border: 1.5px solid var(--line);
  background: var(--surface);
  padding: 0.7rem 0.4rem 0.55rem;
  color: var(--ink);
  transition:
    transform 0.25s cubic-bezier(0.3, 1.6, 0.5, 1),
    border-color 0.2s,
    background-color 0.2s,
    box-shadow 0.2s;
}
.cat:hover {
  transform: translateY(-2px);
}
.cat.active {
  border-color: var(--c);
  background: color-mix(in oklab, var(--c) 14%, var(--surface));
  box-shadow: 0 6px 18px -8px color-mix(in oklab, var(--c) 80%, transparent);
  transform: scale(1.03);
}
.cat.new {
  border-style: dashed;
  color: var(--muted);
  justify-content: center;
}
.cat.new.active {
  --c: var(--primary);
  color: var(--primary-strong);
}
.cat.wiggle {
  animation: wiggle 0.35s ease-in-out infinite alternate;
}
@keyframes wiggle {
  from {
    rotate: -1.2deg;
  }
  to {
    rotate: 1.2deg;
  }
}
.cat-x {
  position: absolute;
  top: -0.35rem;
  right: -0.35rem;
  display: grid;
  place-items: center;
  width: 1.3rem;
  height: 1.3rem;
  border-radius: 9999px;
  background: var(--danger);
  color: white;
  box-shadow: var(--shadow-sm);
  animation: pop-in 0.25s cubic-bezier(0.3, 1.6, 0.5, 1);
}
@keyframes pop-in {
  from {
    transform: scale(0);
  }
}

.new-slot {
  display: grid;
  grid-template-rows: 0fr;
  opacity: 0;
  transition:
    grid-template-rows 0.35s cubic-bezier(0.2, 0.8, 0.2, 1),
    opacity 0.25s;
}
.new-slot.open {
  grid-template-rows: 1fr;
  opacity: 1;
}

.save-btn {
  color: white;
  background: var(--fin-out);
  box-shadow: 0 8px 22px -10px color-mix(in oklab, var(--fin-out) 90%, transparent);
  transition:
    background-color 0.3s,
    transform 0.1s;
}
.save-btn.is-income {
  background: var(--fin-in);
  box-shadow: 0 8px 22px -10px color-mix(in oklab, var(--fin-in) 90%, transparent);
}
.save-btn:hover {
  filter: brightness(1.05);
}

.chip-enter-active,
.chip-leave-active {
  transition: all 0.3s cubic-bezier(0.3, 1.3, 0.5, 1);
}
.chip-enter-from,
.chip-leave-to {
  opacity: 0;
  transform: scale(0.6);
}
.chip-leave-active {
  position: absolute;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
  .cat.wiggle {
    animation: none;
  }
}
</style>
