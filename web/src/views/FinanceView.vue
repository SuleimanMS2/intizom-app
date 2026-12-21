<script setup lang="ts">
import {
  ArrowDownRight,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Minus,
  Plus,
  Receipt,
  TrendingDown,
  TrendingUp,
  Wallet,
  X,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { FinanceEntry, FinanceKind, FinanceSummary } from '@/api/types'
import FinanceBars from '@/components/FinanceBars.vue'
import FinanceDonut, { type DonutItem } from '@/components/FinanceDonut.vue'
import FinanceEntryDialog from '@/components/FinanceEntryDialog.vue'
import { useTween } from '@/composables/useTween'
import { fromISO, relativeLabel, todayISO } from '@/lib/date'
import { categoryName, fmtMoney, isCurrent, PERIODS, periodRange, periodTitle, shiftAnchor, type Period } from '@/lib/finance'
import { colorOf } from '@/lib/habits'
import { useFinance } from '@/stores/finance'
import { useUi } from '@/stores/ui'

const { t, locale } = useI18n()
const fin = useFinance()
const ui = useUi()

// Moliya sahifasi kengroq (dashboard)
ui.wide = true
onBeforeUnmount(() => (ui.wide = false))

// ---------- Davr ----------
const PERIOD_KEY = 'intizom-finance-period'
function readPeriod(): Period {
  try {
    const v = localStorage.getItem(PERIOD_KEY) as Period | null
    return v && PERIODS.includes(v) ? v : 'month'
  } catch {
    return 'month'
  }
}
const period = ref<Period>(readPeriod())
const anchor = ref(todayISO())
const dir = ref<1 | -1>(1)
const range = computed(() => periodRange(period.value, anchor.value))
const title = computed(() => {
  void locale.value
  return periodTitle(period.value, anchor.value)
})
const current = computed(() => isCurrent(period.value, anchor.value))

function setPeriod(p: Period) {
  if (p === period.value) return
  dir.value = PERIODS.indexOf(p) > PERIODS.indexOf(period.value) ? 1 : -1
  period.value = p
  // Davr turi almashganda — bugungi kunni o'z ichiga olgan davrga
  anchor.value = todayISO()
  try {
    localStorage.setItem(PERIOD_KEY, p)
  } catch {
    /* e'tiborsiz */
  }
}
function shift(d: 1 | -1) {
  dir.value = d
  anchor.value = shiftAnchor(period.value, anchor.value, d)
}
function toNow() {
  dir.value = anchor.value < todayISO() ? 1 : -1
  anchor.value = todayISO()
}

// ---------- Ma'lumot ----------
const summary = ref<FinanceSummary | null>(null)
const entries = ref<FinanceEntry[]>([])
const loading = ref(true)
const loadError = ref('')
let seq = 0

async function load() {
  const my = ++seq
  const [start, end] = range.value
  loadError.value = ''
  try {
    const [s, e] = await Promise.all([
      api<FinanceSummary>('/finance/summary', { query: { start, end } }),
      api<FinanceEntry[]>('/finance/entries', { query: { start, end } }),
      fin.load(),
    ])
    if (my !== seq) return
    summary.value = s
    entries.value = e
  } catch (err) {
    if (my === seq) loadError.value = errorMessage(err)
  } finally {
    if (my === seq) loading.value = false
  }
}
watch(range, () => {
  selected.value = undefined
  load()
})
onMounted(load)

// ---------- Raqamlar (silliq sanaladi) ----------
const income = computed(() => summary.value?.income ?? 0)
const expense = computed(() => summary.value?.expense ?? 0)
const balance = computed(() => income.value - expense.value)
const tIncome = useTween(income)
const tExpense = useTween(expense)
const tBalance = useTween(balance)

// Oldingi davrga nisbatan xarajat o'zgarishi (%)
const expenseDelta = computed(() => {
  const prev = summary.value?.prev_expense ?? 0
  if (!prev) return null
  return Math.round(((expense.value - prev) / prev) * 100)
})

// Kuniga o'rtacha: joriy davrda faqat bugungacha bo'lgan kunlar hisoblanadi
const avgDay = computed(() => {
  const [s, e] = range.value
  const end = current.value && todayISO() < e ? todayISO() : e
  const days = Math.round((fromISO(end).getTime() - fromISO(s).getTime()) / 864e5) + 1
  return days > 0 ? expense.value / days : 0
})
const biggest = computed(() =>
  entries.value.filter((e) => e.kind === 'expense').reduce<FinanceEntry | null>((m, e) => (!m || e.amount > m.amount ? e : m), null),
)

// ---------- Kategoriyalar diagrammasi ----------
const donutKind = ref<FinanceKind>('expense')
// undefined — filtr yo'q; null — "Kategoriyasiz"
const selected = ref<number | null | undefined>(undefined)
const donutItems = computed<DonutItem[]>(() => {
  void locale.value
  return (summary.value?.by_category ?? [])
    .filter((c) => c.kind === donutKind.value)
    .map((c) => {
      const cat = c.category_id !== null ? fin.byId.get(c.category_id) : undefined
      return {
        id: c.category_id,
        label: categoryName(cat),
        icon: cat?.icon ?? '❔',
        color: colorOf(cat?.color ?? 'sand'),
        value: c.total,
      }
    })
})
const donutTotal = computed(() => donutItems.value.reduce((s, i) => s + i.value, 0))
function setDonutKind(k: FinanceKind) {
  donutKind.value = k
  selected.value = undefined
}
function toggleSelect(id: number | null | undefined) {
  selected.value = selected.value === id ? undefined : id
}

// ---------- Yozuvlar ro'yxati ----------
const filtered = computed(() =>
  selected.value === undefined
    ? entries.value
    : entries.value.filter((e) => e.kind === donutKind.value && e.category_id === selected.value),
)
const groups = computed(() => {
  void locale.value
  const today = todayISO()
  const map = new Map<string, FinanceEntry[]>()
  for (const e of filtered.value) {
    if (!map.has(e.date)) map.set(e.date, [])
    map.get(e.date)!.push(e)
  }
  return [...map.entries()].map(([date, items]) => ({
    date,
    label: relativeLabel(date, today),
    net: items.reduce((s, e) => s + (e.kind === 'income' ? e.amount : -e.amount), 0),
    items,
  }))
})
const selectedLabel = computed(() => {
  if (selected.value === undefined) return ''
  return donutItems.value.find((i) => i.id === selected.value)?.label ?? ''
})
const entryCat = (e: FinanceEntry) => (e.category_id !== null ? fin.byId.get(e.category_id) : undefined)

// ---------- Qo'shish / tahrirlash ----------
const dialogOpen = ref(false)
const editing = ref<FinanceEntry | null>(null)
const dialogKind = ref<FinanceKind>('expense')
// Yangi yozuv sanasi: joriy davrda — bugun, aks holda davrning oxirgi kuni
const dialogDate = computed(() => (current.value ? todayISO() : range.value[1]))
const flash = ref<number | null>(null)

function openAdd(kind: FinanceKind) {
  editing.value = null
  dialogKind.value = kind
  dialogOpen.value = true
}
function openEdit(e: FinanceEntry) {
  editing.value = e
  dialogOpen.value = true
}
async function onSaved(e: FinanceEntry, isNew: boolean) {
  dialogOpen.value = false
  ui.toast(t('finance.saved'))
  // Filtrga mos kelmasa, yangi yozuv ko'rinishi uchun filtr olib tashlanadi
  if (selected.value !== undefined && (e.kind !== donutKind.value || e.category_id !== selected.value)) selected.value = undefined
  await load()
  if (isNew) {
    flash.value = e.id
    window.setTimeout(() => (flash.value = null), 1600)
  }
}
async function onDeleted(e: FinanceEntry) {
  dialogOpen.value = false
  await load()
  ui.toast(t('finance.deleted'), 'success', {
    label: t('common.undo'),
    run: async () => {
      try {
        await api('/finance/entries', {
          method: 'POST',
          body: {
            kind: e.kind,
            amount: e.amount,
            category_id: e.category_id,
            date: e.date,
            note: e.note,
          },
        })
        await load()
      } catch (err) {
        ui.toast(errorMessage(err), 'error')
      }
    },
  })
}

const showBars = computed(() => period.value !== 'day')
</script>

<template>
  <div class="finance mx-auto max-w-6xl space-y-5">
    <!-- Sarlavha -->
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-extrabold tracking-tight sm:text-3xl">
          {{ t('finance.title') }}
        </h1>
        <p class="mt-1 text-sm text-muted">{{ t('finance.subtitle') }}</p>
      </div>
      <div class="flex gap-2">
        <button class="btn add-btn out" @click="openAdd('expense')">
          <Minus class="size-4" stroke-width="3" /> {{ t('finance.expense') }}
        </button>
        <button class="btn add-btn in" @click="openAdd('income')">
          <Plus class="size-4" stroke-width="3" /> {{ t('finance.income') }}
        </button>
      </div>
    </header>

    <!-- Davr tanlash -->
    <div class="card flex flex-wrap items-center gap-3 p-2 sm:flex-nowrap">
      <div class="period-seg" role="radiogroup" :aria-label="t('finance.periodLabel')" :style="{ '--i': PERIODS.indexOf(period) }">
        <span class="period-pill" aria-hidden="true" />
        <button
          v-for="p in PERIODS"
          :key="p"
          role="radio"
          :aria-checked="period === p"
          class="period-btn"
          :class="{ active: period === p }"
          @click="setPeriod(p)"
        >
          {{ t(`finance.period.${p}`) }}
        </button>
      </div>
      <div class="flex min-w-0 flex-1 items-center justify-between gap-1">
        <button class="icon-btn" :aria-label="t('finance.prev')" @click="shift(-1)">
          <ChevronLeft class="size-5" />
        </button>
        <div class="relative grid min-w-0 flex-1 place-items-center overflow-hidden">
          <Transition :name="dir > 0 ? 'slide-l' : 'slide-r'" mode="out-in">
            <p :key="title" class="truncate text-center font-extrabold first-letter:uppercase">
              {{ title }}
            </p>
          </Transition>
        </div>
        <Transition name="fade">
          <button v-if="!current" class="now-chip" @click="toNow">
            {{ t('finance.toNow') }}
          </button>
        </Transition>
        <button class="icon-btn" :aria-label="t('finance.next')" @click="shift(1)">
          <ChevronRight class="size-5" />
        </button>
      </div>
    </div>

    <!-- Yuklanish -->
    <div v-if="loading" class="grid gap-4 lg:grid-cols-3">
      <div class="h-52 animate-pulse rounded-[1.75rem] bg-surface-2 lg:col-span-2" />
      <div class="h-52 animate-pulse rounded-[1.25rem] bg-surface-2" />
      <div class="h-72 animate-pulse rounded-[1.25rem] bg-surface-2" />
      <div class="h-72 animate-pulse rounded-[1.25rem] bg-surface-2 lg:col-span-2" />
    </div>

    <div v-else-if="loadError" class="card px-6 py-10 text-center">
      <p class="font-bold">{{ loadError }}</p>
      <button class="btn btn-soft mt-4" @click="load">↻</button>
    </div>

    <template v-else-if="summary">
      <div class="grid gap-4 lg:grid-cols-3">
        <!-- Qoldiq kartasi -->
        <section class="hero rise lg:col-span-2">
          <div class="hero-shine" aria-hidden="true" />
          <div class="relative flex items-start justify-between gap-3">
            <div>
              <p class="flex items-center gap-2 text-sm font-bold text-white/75"><Wallet class="size-4" /> {{ t('finance.balance') }}</p>
              <p class="mt-2 text-[clamp(2rem,6vw,3.2rem)] font-extrabold leading-none tracking-tight tabular-nums">
                {{ fmtMoney(tBalance) }}
                <span class="text-base font-bold text-white/70">{{ t('finance.currency') }}</span>
              </p>
            </div>
            <span class="coin" aria-hidden="true">💰</span>
          </div>
          <div class="relative mt-6 grid grid-cols-2 gap-3">
            <div class="hero-tile">
              <span class="tile-ico in"><ArrowDownRight class="size-4" /></span>
              <div class="min-w-0">
                <p class="text-xs font-bold text-white/70">
                  {{ t('finance.income') }}
                </p>
                <p class="truncate text-[clamp(1rem,4.6vw,1.25rem)] font-extrabold tabular-nums">+{{ fmtMoney(tIncome) }}</p>
              </div>
            </div>
            <div class="hero-tile">
              <span class="tile-ico out"><ArrowUpRight class="size-4" /></span>
              <div class="min-w-0">
                <p class="text-xs font-bold text-white/70">
                  {{ t('finance.expense') }}
                </p>
                <p class="truncate text-[clamp(1rem,4.6vw,1.25rem)] font-extrabold tabular-nums">−{{ fmtMoney(tExpense) }}</p>
              </div>
            </div>
          </div>
          <p class="relative mt-4 flex items-center gap-1.5 text-xs font-semibold text-white/75">
            <template v-if="expenseDelta !== null">
              <component :is="expenseDelta > 0 ? TrendingUp : TrendingDown" class="size-4" />
              <span class="delta" :class="expenseDelta > 0 ? 'up' : 'down'">{{ expenseDelta > 0 ? '+' : '' }}{{ expenseDelta }}%</span>
              {{ t('finance.expense').toLowerCase() }} {{ t('finance.vsPrev') }}
            </template>
            <template v-else>{{ t('finance.noPrev') }}</template>
          </p>
        </section>

        <!-- Qisqa ko'rsatkichlar -->
        <section class="grid gap-3 sm:grid-cols-3 lg:grid-cols-1">
          <div class="card stat rise" style="--d: 60ms">
            <span class="stat-ico" style="--c: var(--fin-out)"><TrendingDown class="size-5" /></span>
            <div class="min-w-0">
              <p class="text-xs font-bold text-muted">
                {{ t('finance.avgDay') }}
              </p>
              <p class="truncate text-lg font-extrabold tabular-nums">
                {{ fmtMoney(avgDay) }}
                <span class="text-xs text-muted">{{ t('finance.currency') }}</span>
              </p>
            </div>
          </div>
          <div class="card stat rise" style="--d: 120ms">
            <span
              class="stat-ico"
              :style="{
                '--c': biggest ? colorOf(entryCat(biggest)?.color ?? 'sand') : 'var(--muted)',
              }"
            >
              <span class="text-lg leading-none">{{ biggest ? (entryCat(biggest)?.icon ?? '❔') : '—' }}</span>
            </span>
            <div class="min-w-0">
              <p class="text-xs font-bold text-muted">
                {{ t('finance.biggest') }}
              </p>
              <p class="truncate text-lg font-extrabold tabular-nums">
                <template v-if="biggest"
                  >{{ fmtMoney(biggest.amount) }}
                  <span class="text-xs text-muted">· {{ biggest.note || categoryName(entryCat(biggest)) }}</span></template
                >
                <template v-else>—</template>
              </p>
            </div>
          </div>
          <div class="card stat rise" style="--d: 180ms">
            <span class="stat-ico" style="--c: var(--primary)"><Receipt class="size-5" /></span>
            <div class="min-w-0">
              <p class="text-xs font-bold text-muted">
                {{ t('finance.entries') }}
              </p>
              <p class="text-lg font-extrabold tabular-nums">
                {{ t('finance.entriesCount', { n: summary.count }) }}
              </p>
            </div>
          </div>
        </section>

        <!-- Bo'sh holat -->
        <section v-if="!summary.count" class="card empty rise lg:col-span-3" style="--d: 120ms">
          <div class="empty-art" aria-hidden="true"><span>🪙</span><span>💵</span><span>🧾</span></div>
          <p class="mt-5 text-lg font-extrabold">
            {{ t('finance.emptyTitle') }}
          </p>
          <p class="mx-auto mt-1 max-w-sm text-sm text-muted">
            {{ t('finance.emptyText') }}
          </p>
          <div class="mt-5 flex flex-wrap justify-center gap-2">
            <button class="btn add-btn out" @click="openAdd('expense')">
              <Minus class="size-4" stroke-width="3" />
              {{ t('finance.addExpense') }}
            </button>
            <button class="btn add-btn in" @click="openAdd('income')">
              <Plus class="size-4" stroke-width="3" />
              {{ t('finance.addIncome') }}
            </button>
          </div>
        </section>

        <template v-else>
          <!-- Kategoriyalar -->
          <section class="card rise self-start p-5 lg:sticky lg:top-6" style="--d: 120ms">
            <div class="flex items-center justify-between gap-2">
              <h2 class="font-extrabold">
                {{ donutKind === 'expense' ? t('finance.spentWhere') : t('finance.cameFrom') }}
              </h2>
              <div class="mini-seg" role="radiogroup">
                <button
                  v-for="k in ['expense', 'income'] as const"
                  :key="k"
                  role="radio"
                  :aria-checked="donutKind === k"
                  :class="{ active: donutKind === k, [k]: true }"
                  @click="setDonutKind(k)"
                >
                  {{ k === 'expense' ? t('finance.expense') : t('finance.income') }}
                </button>
              </div>
            </div>

            <div v-if="donutItems.length" class="mt-4">
              <FinanceDonut
                :key="`${donutKind}-${range[0]}`"
                :items="donutItems"
                :selected="selected"
                :center-label="donutKind === 'expense' ? t('finance.expense') : t('finance.income')"
                :currency="t('finance.currency')"
                @select="toggleSelect"
              />
              <ul class="mt-5 space-y-1">
                <li v-for="(it, i) in donutItems" :key="String(it.id)">
                  <button
                    class="legend"
                    :class="{
                      on: selected === it.id,
                      off: selected !== undefined && selected !== it.id,
                    }"
                    :style="{ '--c': it.color }"
                    @click="toggleSelect(it.id)"
                  >
                    <span class="legend-ico">{{ it.icon }}</span>
                    <span class="min-w-0 flex-1 text-left">
                      <span class="flex items-baseline justify-between gap-2">
                        <span class="truncate text-sm font-bold">{{ it.label }}</span>
                        <span class="shrink-0 text-sm font-extrabold tabular-nums">{{ fmtMoney(it.value) }}</span>
                      </span>
                      <span class="mt-1.5 flex items-center gap-2">
                        <span class="track"
                          ><span
                            class="fill"
                            :style="{
                              width: `${(it.value / donutTotal) * 100}%`,
                              animationDelay: `${i * 60}ms`,
                            }"
                        /></span>
                        <span class="w-9 shrink-0 text-right text-[11px] font-bold tabular-nums text-muted"
                          >{{ Math.round((it.value / donutTotal) * 100) }}%</span
                        >
                      </span>
                    </span>
                  </button>
                </li>
              </ul>
            </div>
            <p v-else class="py-14 text-center text-sm font-semibold text-muted">
              {{ t('finance.emptyChart') }}
            </p>
          </section>

          <div class="space-y-4 lg:col-span-2">
            <!-- Kunlar kesimida -->
            <section v-if="showBars" class="card rise p-5" style="--d: 180ms">
              <div class="mb-6 flex items-center justify-between gap-2">
                <h2 class="font-extrabold">{{ t('finance.dynamics') }}</h2>
                <div class="mini-seg" role="radiogroup">
                  <button
                    v-for="k in ['expense', 'income'] as const"
                    :key="k"
                    role="radio"
                    :aria-checked="donutKind === k"
                    :class="{ active: donutKind === k, [k]: true }"
                    @click="setDonutKind(k)"
                  >
                    {{ k === 'expense' ? t('finance.expense') : t('finance.income') }}
                  </button>
                </div>
              </div>
              <FinanceBars
                :days="summary.days"
                :kind="donutKind"
                :label="donutKind === 'expense' ? t('finance.expense') : t('finance.income')"
              />
            </section>

            <!-- Yozuvlar -->
            <section class="card rise overflow-hidden" style="--d: 240ms">
              <div class="flex items-center justify-between gap-2 px-5 pb-2 pt-5">
                <h2 class="font-extrabold">{{ t('finance.entries') }}</h2>
                <Transition name="fade">
                  <button
                    v-if="selected !== undefined"
                    class="filter-chip"
                    :aria-label="t('finance.clearFilter')"
                    @click="selected = undefined"
                  >
                    {{ selectedLabel }} <X class="size-3.5" />
                  </button>
                </Transition>
              </div>
              <TransitionGroup tag="div" name="list" class="pb-2">
                <div v-for="g in groups" :key="g.date">
                  <div class="flex items-center justify-between px-5 pb-1.5 pt-3 text-xs font-bold text-muted">
                    <span class="first-letter:uppercase">{{ g.label }}</span>
                    <span class="tabular-nums" :class="g.net >= 0 ? 'text-[color:var(--fin-in)]' : ''"
                      >{{ g.net >= 0 ? '+' : '' }}{{ fmtMoney(g.net) }}</span
                    >
                  </div>
                  <button
                    v-for="e in g.items"
                    :key="e.id"
                    class="entry"
                    :class="{ flash: flash === e.id }"
                    :style="{ '--c': colorOf(entryCat(e)?.color ?? 'sand') }"
                    @click="openEdit(e)"
                  >
                    <span class="entry-ico">{{ entryCat(e)?.icon ?? '❔' }}</span>
                    <span class="min-w-0 flex-1 text-left">
                      <span class="block truncate font-bold">{{ categoryName(entryCat(e)) }}</span>
                      <span v-if="e.note" class="block truncate text-xs text-muted">{{ e.note }}</span>
                    </span>
                    <span class="amount tabular-nums" :class="e.kind"> {{ e.kind === 'income' ? '+' : '−' }}{{ fmtMoney(e.amount) }} </span>
                  </button>
                </div>
              </TransitionGroup>
            </section>
          </div>
        </template>
      </div>
    </template>

    <FinanceEntryDialog
      :open="dialogOpen"
      :entry="editing"
      :kind="dialogKind"
      :date="dialogDate"
      @close="dialogOpen = false"
      @saved="onSaved"
      @deleted="onDeleted"
    />
  </div>
</template>

<style scoped>
/* ---------- Qo'shish tugmalari ---------- */
.add-btn {
  color: white;
  padding-inline: 1rem;
  box-shadow: 0 8px 20px -10px var(--tone);
  transition:
    transform 0.15s,
    box-shadow 0.2s,
    filter 0.2s;
}
.add-btn.out {
  --tone: var(--fin-out);
  background: linear-gradient(135deg, color-mix(in oklab, var(--fin-out) 85%, white), var(--fin-out));
}
.add-btn.in {
  --tone: var(--fin-in);
  background: linear-gradient(135deg, color-mix(in oklab, var(--fin-in) 85%, white), var(--fin-in));
}
.add-btn:hover {
  transform: translateY(-1px);
  filter: brightness(1.05);
  box-shadow: 0 12px 26px -10px var(--tone);
}

/* ---------- Davr ---------- */
.period-seg {
  position: relative;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  flex-shrink: 0;
  width: 100%;
  padding: 0.25rem;
  border-radius: 0.9rem;
  background: var(--surface-2);
}
@media (min-width: 640px) {
  .period-seg {
    width: 17rem;
  }
}
.period-pill {
  position: absolute;
  top: 0.25rem;
  bottom: 0.25rem;
  left: 0.25rem;
  width: calc((100% - 0.5rem) / 3);
  border-radius: 0.7rem;
  background: var(--surface);
  box-shadow:
    0 1px 2px rgb(0 0 0 / 0.06),
    0 4px 12px -4px rgb(0 0 0 / 0.14);
  transform: translateX(calc(var(--i) * 100%));
  transition: transform 0.4s cubic-bezier(0.3, 1.3, 0.5, 1);
}
.period-btn {
  position: relative;
  z-index: 1;
  padding: 0.5rem;
  border-radius: 0.7rem;
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--muted);
  transition: color 0.2s;
}
.period-btn.active {
  color: var(--ink);
}
.now-chip {
  flex-shrink: 0;
  border-radius: 9999px;
  background: var(--primary-soft);
  padding: 0.3rem 0.7rem;
  font-size: 0.75rem;
  font-weight: 800;
  color: var(--primary-strong);
}

/* ---------- Qoldiq kartasi ---------- */
.hero {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  border-radius: 1.75rem;
  padding: 1.5rem;
  color: white;
  background: linear-gradient(125deg, #3d6b5a, #2f5a4a 35%, #3a7486 65%, #5b5a9a);
  background-size: 200% 200%;
  animation: pan 16s ease-in-out infinite alternate;
  box-shadow: 0 24px 60px -28px rgb(47 90 74 / 0.8);
}
@media (min-width: 640px) {
  .hero {
    padding: 1.75rem 2rem;
  }
}
@keyframes pan {
  to {
    background-position: 100% 100%;
  }
}
.hero-shine {
  position: absolute;
  inset: -60%;
  z-index: -1;
  background: conic-gradient(from 0deg, transparent 0 70%, rgb(255 255 255 / 0.12) 80%, transparent 90%);
  animation: rotate 14s linear infinite;
}
@keyframes rotate {
  to {
    transform: rotate(360deg);
  }
}
.coin {
  font-size: 2.4rem;
  line-height: 1;
  filter: drop-shadow(0 8px 14px rgb(0 0 0 / 0.25));
  animation: float 4s ease-in-out infinite;
}
@keyframes float {
  50% {
    transform: translateY(-6px) rotate(-6deg);
  }
}
.hero-tile {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
  border-radius: 1.1rem;
  border: 1px solid rgb(255 255 255 / 0.14);
  background: rgb(255 255 255 / 0.1);
  padding: 0.75rem 0.9rem;
  backdrop-filter: blur(6px);
}
.tile-ico {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2rem;
  height: 2rem;
  border-radius: 9999px;
  color: white;
}
.tile-ico.in {
  background: rgb(111 199 160 / 0.45);
}
.tile-ico.out {
  background: rgb(236 142 119 / 0.5);
}
/* Tor telefonda summalar to'liq ko'rinsin */
@media (max-width: 420px) {
  .tile-ico {
    display: none;
  }
  .hero-tile {
    padding: 0.65rem 0.8rem;
  }
}
.delta {
  border-radius: 9999px;
  padding: 0.05rem 0.45rem;
  font-weight: 800;
}
.delta.up {
  background: rgb(236 142 119 / 0.35);
}
.delta.down {
  background: rgb(111 199 160 / 0.35);
}

/* ---------- Ko'rsatkichlar ---------- */
.stat {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 1rem 1.1rem;
}
.stat-ico {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.6rem;
  height: 2.6rem;
  border-radius: 0.9rem;
  color: var(--c);
  background: color-mix(in oklab, var(--c) 15%, var(--surface));
}

/* ---------- Kategoriyalar ---------- */
.mini-seg {
  display: flex;
  gap: 0.25rem;
  border-radius: 9999px;
  background: var(--surface-2);
  padding: 0.2rem;
}
.mini-seg button {
  border-radius: 9999px;
  padding: 0.3rem 0.75rem;
  font-size: 0.75rem;
  font-weight: 800;
  color: var(--muted);
  transition: all 0.2s;
}
.mini-seg button.active {
  color: white;
}
.mini-seg button.active.expense {
  background: var(--fin-out);
}
.mini-seg button.active.income {
  background: var(--fin-in);
}
.legend {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 0.75rem;
  border-radius: 0.9rem;
  padding: 0.5rem 0.6rem;
  transition:
    background-color 0.2s,
    opacity 0.2s;
}
.legend:hover,
.legend.on {
  background: color-mix(in oklab, var(--c) 10%, transparent);
}
.legend.off {
  opacity: 0.45;
}
.legend-ico {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.2rem;
  height: 2.2rem;
  border-radius: 0.75rem;
  font-size: 1.05rem;
  background: color-mix(in oklab, var(--c) 18%, var(--surface));
}
.track {
  position: relative;
  height: 0.4rem;
  flex: 1;
  overflow: hidden;
  border-radius: 9999px;
  background: var(--surface-2);
}
.fill {
  position: absolute;
  inset: 0 auto 0 0;
  border-radius: inherit;
  background: var(--c);
  animation: grow 0.9s cubic-bezier(0.2, 0.8, 0.2, 1) backwards;
  transition: width 0.6s cubic-bezier(0.2, 0.8, 0.2, 1);
}
@keyframes grow {
  from {
    width: 0;
  }
}

/* ---------- Yozuvlar ---------- */
.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border-radius: 9999px;
  background: var(--primary-soft);
  padding: 0.3rem 0.6rem 0.3rem 0.8rem;
  font-size: 0.75rem;
  font-weight: 800;
  color: var(--primary-strong);
}
.entry {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 0.85rem;
  padding: 0.65rem 1.25rem;
  transition: background-color 0.2s;
}
.entry:hover {
  background: color-mix(in oklab, var(--ink) 4%, transparent);
}
.entry.flash {
  animation: flash 1.6s ease;
}
@keyframes flash {
  0%,
  40% {
    background: color-mix(in oklab, var(--c) 22%, transparent);
  }
}
.entry-ico {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.6rem;
  height: 2.6rem;
  border-radius: 0.9rem;
  font-size: 1.2rem;
  background: color-mix(in oklab, var(--c) 18%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in oklab, var(--c) 25%, transparent);
}
.amount {
  flex-shrink: 0;
  font-weight: 800;
}
.amount.income {
  color: var(--fin-in);
}

/* ---------- Bo'sh holat ---------- */
.empty {
  padding: 2.5rem 1.5rem;
  text-align: center;
}
.empty-art {
  display: flex;
  justify-content: center;
  gap: 0.75rem;
  font-size: 2.2rem;
}
.empty-art span {
  animation: float 3.6s ease-in-out infinite;
}
.empty-art span:nth-child(2) {
  animation-delay: -1.2s;
}
.empty-art span:nth-child(3) {
  animation-delay: -2.4s;
}

/* ---------- O'tishlar ---------- */
.rise {
  animation: rise-in 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) backwards;
  animation-delay: var(--d, 0ms);
}
@keyframes rise-in {
  from {
    opacity: 0;
    transform: translateY(14px);
  }
}
.slide-l-enter-active,
.slide-l-leave-active,
.slide-r-enter-active,
.slide-r-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}
.slide-l-enter-from,
.slide-r-leave-to {
  opacity: 0;
  transform: translateX(14px);
}
.slide-l-leave-to,
.slide-r-enter-from {
  opacity: 0;
  transform: translateX(-14px);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.list-enter-active,
.list-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.3s ease;
}
.list-enter-from,
.list-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
.list-move {
  transition: transform 0.3s ease;
}

@media (prefers-reduced-motion: reduce) {
  .hero,
  .hero-shine,
  .coin,
  .empty-art span,
  .rise,
  .fill {
    animation: none;
  }
}
</style>
