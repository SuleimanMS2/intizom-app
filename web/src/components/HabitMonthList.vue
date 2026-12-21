<script setup lang="ts">
/**
 * Odatlar ro'yxat ko'rinishida: tepada oy kunlari, har odat qatorida har kun uchun katak.
 * Ketma-ket bajarilgan kunlar bitta lentaga qo'shilib ketadi — seriya ko'zga tashlanadi.
 */
import { Check, ChevronLeft, ChevronRight } from '@lucide/vue'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { Habit } from '@/api/types'
import { addDays, addMonths, formatDay, fromISO, monthTitle, startOfMonth, weekdaysShort, weekdayIndex } from '@/lib/date'
import { colorOf } from '@/lib/habits'
import { useUi } from '@/stores/ui'

const props = defineProps<{ habits: Habit[]; today: string; readonly?: boolean }>()
const emit = defineEmits<{ updated: [habit: Habit]; open: [habit: Habit] }>()
const { t, locale } = useI18n()
const ui = useUi()

const month = ref(startOfMonth(props.today))
const isCurrentMonth = computed(() => month.value === startOfMonth(props.today))
const days = computed(() => {
  const first = fromISO(month.value)
  const count = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate()
  return Array.from({ length: count }, (_, i) => addDays(month.value, i))
})
const title = computed(() => {
  void locale.value
  return monthTitle(month.value)
})
const wd = computed(() => {
  void locale.value
  return weekdaysShort()
})

/** habit_id -> bajarilgan kunlar (shu oy) */
const logs = ref<Record<number, Set<string>>>({})
const loading = ref(false)
const busy = ref(new Set<string>())
let seq = 0

async function load() {
  const s = ++seq
  loading.value = true
  try {
    const list = await api<{ habit_id: number; dates: string[] }[]>('/habits/logs', {
      query: { start: month.value, end: days.value[days.value.length - 1] },
    })
    if (s !== seq) return
    logs.value = Object.fromEntries(list.map((x) => [x.habit_id, new Set(x.dates)]))
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    if (s === seq) loading.value = false
  }
}

const isDone = (h: Habit, iso: string) => !!logs.value[h.id]?.has(iso)
const isPlanned = (h: Habit, iso: string) => iso >= h.start_date && h.days.includes(weekdayIndex(iso))

type Cell = 'done' | 'open' | 'off' | 'future'
function state(h: Habit, iso: string): Cell {
  if (isDone(h, iso)) return 'done'
  if (iso > props.today) return 'future'
  return isPlanned(h, iso) ? 'open' : 'off'
}

/** Shu oydagi foiz: bajarilgan / rejadagi (bugungacha) */
function percent(h: Habit): number {
  const planned = days.value.filter((d) => d <= props.today && isPlanned(h, d)).length
  const done = days.value.filter((d) => isDone(h, d)).length
  return planned ? Math.min(100, Math.round((done / planned) * 100)) : 0
}

async function toggle(h: Habit, iso: string) {
  const st = state(h, iso)
  if (props.readonly || st === 'future' || st === 'off') return
  const key = `${h.id}:${iso}`
  if (busy.value.has(key)) return
  const willBeDone = st !== 'done'
  const set = new Set(logs.value[h.id] ?? [])
  if (willBeDone) set.add(iso)
  else set.delete(iso)
  logs.value = { ...logs.value, [h.id]: set }
  if (willBeDone) navigator.vibrate?.(10)
  busy.value.add(key)
  try {
    const updated = await api<Habit>(`/habits/${h.id}/logs/${iso}`, {
      method: willBeDone ? 'PUT' : 'DELETE',
      query: { today: props.today },
    })
    emit('updated', updated)
  } catch (e) {
    const back = new Set(logs.value[h.id] ?? [])
    if (willBeDone) back.delete(iso)
    else back.add(iso)
    logs.value = { ...logs.value, [h.id]: back }
    ui.toast(errorMessage(e), 'error')
  } finally {
    busy.value.delete(key)
  }
}

function cellLabel(h: Habit, iso: string): string {
  const st = state(h, iso)
  const status = st === 'done' ? t('habits.cellDone') : st === 'open' ? t('habits.cellOpen') : t('habits.cellOff')
  return `${h.name}, ${formatDay(iso)}: ${status}`
}

// Telefonda: bugungi ustunni ko'rinadigan joyga aylantirish
const scroller = ref<HTMLElement | null>(null)
async function scrollToToday() {
  await nextTick()
  const el = scroller.value?.querySelector<HTMLElement>('[data-today]')
  const box = scroller.value
  if (!el || !box || box.scrollWidth <= box.clientWidth) return
  box.scrollLeft = Math.max(0, el.offsetLeft - box.clientWidth + 96)
}

watch(month, () => load())
// Ro'yxatga yangi odat qo'shilsa — belgilarni yangilash
watch(
  () => props.habits.map((h) => h.id).join(','),
  () => load(),
)
onMounted(async () => {
  await load()
  scrollToToday()
})
</script>

<template>
  <section class="sheet" :class="{ 'is-loading': loading }">
    <header class="flex items-center justify-between gap-3 px-4 pb-2 pt-3 sm:px-5">
      <div class="flex items-center gap-1">
        <button class="icon-btn size-8!" :aria-label="t('habits.prevMonth')" @click="month = addMonths(month, -1)">
          <ChevronLeft class="size-4" />
        </button>
        <p class="min-w-32 text-center font-bold tabular-nums" aria-live="polite">{{ title }}</p>
        <button class="icon-btn size-8!" :aria-label="t('habits.nextMonth')" :disabled="isCurrentMonth" @click="month = addMonths(month, 1)">
          <ChevronRight class="size-4" />
        </button>
      </div>
      <button v-if="!isCurrentMonth" class="text-sm font-semibold text-primary-strong hover:underline" @click="month = startOfMonth(today); scrollToToday()">
        {{ t('habits.thisMonth') }}
      </button>
    </header>

    <div ref="scroller" class="scroller">
      <div class="grid-wrap" :style="{ '--n': days.length }" role="grid" :aria-label="title">
        <!-- Kunlar sarlavhasi -->
        <div class="row head" role="row">
          <div class="name-col" role="columnheader" />
          <div
            v-for="d in days"
            :key="d"
            class="day-head"
            :class="{ today: d === today, weekend: weekdayIndex(d) >= 5 }"
            :data-today="d === today ? '' : undefined"
            role="columnheader"
            :aria-label="formatDay(d)"
          >
            <span class="wd">{{ wd[weekdayIndex(d)].slice(0, 2) }}</span>
            <span class="num">{{ fromISO(d).getDate() }}</span>
          </div>
          <div class="pct-col" role="columnheader" />
        </div>

        <!-- Odatlar -->
        <div v-for="h in habits" :key="h.id" class="row habit" role="row" :data-morph="`h${h.id}`" :data-morph-label="h.name" :data-morph-icon="h.icon" :data-morph-color="colorOf(h.color)" :style="{ '--c': colorOf(h.color) }">
          <button class="name-col name-btn" role="rowheader" :title="h.name" @click="emit('open', h)">
            <span class="tint-soft grid size-7 shrink-0 place-items-center rounded-lg text-[15px]">{{ h.icon }}</span>
            <span class="truncate text-sm font-semibold">{{ h.name }}</span>
          </button>
          <button
            v-for="d in days"
            :key="d"
            class="cell"
            :class="[
              `is-${state(h, d)}`,
              {
                today: d === today,
                'join-l': isDone(h, d) && isDone(h, addDays(d, -1)) && d !== month,
                'join-r': isDone(h, d) && isDone(h, addDays(d, 1)) && d !== days[days.length - 1],
              },
            ]"
            role="gridcell"
            :aria-pressed="state(h, d) === 'done'"
            :aria-label="cellLabel(h, d)"
            :disabled="readonly || state(h, d) === 'future' || state(h, d) === 'off'"
            @click="toggle(h, d)"
          >
            <span class="mark">
              <Check v-if="state(h, d) === 'done' && !(isDone(h, addDays(d, -1)) && d !== month)" class="size-3" :stroke-width="3.5" />
            </span>
          </button>
          <div class="pct-col pct" role="gridcell" :aria-label="`${percent(h)}%`">
            <svg class="pct-ring" viewBox="0 0 36 36" aria-hidden="true">
              <circle class="pct-track" cx="18" cy="18" r="15.5" />
              <circle
                class="pct-fill"
                cx="18"
                cy="18"
                r="15.5"
                pathLength="100"
                :stroke-dasharray="`${percent(h)} 100`"
              />
            </svg>
            <span class="pct-num tabular-nums">{{ percent(h) }}<small>%</small></span>
          </div>
        </div>
      </div>
    </div>

    <footer class="legend">
      <span><i class="sw sw-done" /> {{ t('habits.legendDone') }}</span>
      <span><i class="sw sw-open" /> {{ t('habits.legendOpen') }}</span>
      <span><i class="sw sw-off" /> {{ t('habits.legendOff') }}</span>
    </footer>
  </section>
</template>

<style scoped>
.sheet {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 1.5rem;
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  transition: opacity 0.2s;
}
.sheet.is-loading .grid-wrap {
  opacity: 0.55;
}
.scroller {
  overflow-x: auto;
  overscroll-behavior-x: contain;
  scrollbar-width: thin;
}
.grid-wrap {
  --name-w: 9.5rem;
  --cell-min: 1.35rem;
  width: max-content;
  min-width: 100%;
  transition: opacity 0.2s;
}
@media (min-width: 640px) {
  .grid-wrap {
    --name-w: 12rem;
    --cell-min: 1.6rem;
  }
}
.row {
  display: grid;
  grid-template-columns: var(--name-w) repeat(var(--n), minmax(var(--cell-min), 1fr)) 3.5rem;
  align-items: center;
}
.row.habit {
  border-top: 1px solid var(--line);
}

/* Odat nomi ustuni chapda qotib turadi */
.name-col {
  position: sticky;
  left: 0;
  z-index: 1;
  height: 100%;
  background: var(--surface);
  padding-left: 1rem;
}
.name-btn {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-width: 0;
  padding-right: 0.6rem;
  text-align: left;
  box-shadow: 8px 0 10px -10px rgb(0 0 0 / 0.25);
}
.name-btn:hover span:last-child {
  text-decoration: underline;
  text-decoration-color: var(--line);
  text-underline-offset: 3px;
}
@media (min-width: 640px) {
  .name-col {
    padding-left: 1.25rem;
  }
  .name-btn {
    box-shadow: none;
  }
}

.day-head {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0.25rem 0 0.4rem;
  font-size: 11px;
  line-height: 1.25;
  color: var(--muted);
}
.day-head .wd {
  font-size: 10px;
  font-weight: 600;
  opacity: 0.8;
}
.day-head .num {
  display: grid;
  place-items: center;
  min-width: 1.15rem;
  height: 1.15rem;
  margin-top: 1px;
  border-radius: 0.4rem;
  font-weight: 700;
  color: var(--ink);
}
.day-head.weekend .num {
  color: var(--accent-ink);
}
.day-head.today .num {
  background: var(--ink);
  color: var(--surface);
}

/* Katak: ichki "mark" — bajarilgan kunlar qo'shnisi bilan birlashadi */
.cell {
  position: relative;
  height: 2.5rem;
  display: grid;
  align-items: center;
}
.cell.today {
  background: color-mix(in oklab, var(--surface-2) 70%, transparent);
}
.mark {
  display: grid;
  place-items: center;
  height: 1.3rem;
  margin: 0 3px;
  border-radius: 0.45rem;
  color: #fff;
  transition: background-color 0.18s, border-color 0.18s, margin 0.18s, border-radius 0.18s, transform 0.15s;
}
.is-open .mark {
  border: 1.5px solid color-mix(in oklab, var(--c) 35%, var(--line));
}
.is-open:hover .mark {
  background: color-mix(in oklab, var(--c) 16%, transparent);
  border-color: var(--c);
}
.is-open:active .mark,
.is-done:active .mark {
  transform: scale(0.88);
}
.is-done .mark {
  background: var(--c);
}
.join-l .mark {
  margin-left: 0;
  border-top-left-radius: 0;
  border-bottom-left-radius: 0;
}
.join-r .mark {
  margin-right: 0;
  border-top-right-radius: 0;
  border-bottom-right-radius: 0;
}
.is-off .mark {
  width: 4px;
  height: 4px;
  margin: 0 auto;
  border-radius: 9999px;
  background: var(--line);
}
.is-future .mark {
  border: 1.5px dashed var(--line);
  opacity: 0.6;
}
.cell:disabled {
  cursor: default;
}

.pct-col {
  position: sticky;
  right: 0;
  align-self: stretch;
  display: grid;
  align-items: center;
  background: var(--surface);
}
.pct {
  position: sticky;
  justify-items: end;
  padding-right: 0.75rem;
}
/* Oylik foiz: odat rangidagi kichik progress halqasi, ichida son */
.pct-ring {
  grid-area: 1 / 1;
  width: 2.1rem;
  height: 2.1rem;
  transform: rotate(-90deg);
}
.pct-track,
.pct-fill {
  fill: none;
  stroke-width: 3.2;
}
.pct-track {
  stroke: color-mix(in oklab, var(--c) 14%, var(--surface-2));
}
.pct-fill {
  stroke: var(--c);
  stroke-linecap: round;
  transition: stroke-dasharray 0.6s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.pct-num {
  grid-area: 1 / 1;
  width: 2.1rem;
  text-align: center;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--ink);
}
.pct-num small {
  font-size: 7px;
  font-weight: 700;
  color: var(--muted);
}

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem 1.1rem;
  padding: 0.7rem 1.25rem 0.85rem;
  border-top: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
}
.legend span {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}
.sw {
  display: inline-block;
  width: 1.4rem;
  height: 0.7rem;
  border-radius: 0.3rem;
}
.sw-done {
  width: 1.9rem;
  background: var(--primary);
}
.sw-open {
  width: 0.8rem;
  height: 0.8rem;
  border: 1.5px solid var(--line);
}
.sw-off {
  width: 4px;
  height: 4px;
  border-radius: 9999px;
  background: var(--muted);
  opacity: 0.5;
}
/* Keng ekranda butun joyni oladi: kataklar va sanalar kattaroq */
@media (min-width: 1280px) {
  .grid-wrap {
    --name-w: 15rem;
    --cell-min: 2rem;
  }
  .day-head {
    font-size: 12px;
  }
  .day-head .num {
    min-width: 1.6rem;
    height: 1.6rem;
    font-size: 13px;
  }
  .cell {
    height: 3rem;
  }
  .mark {
    height: 1.75rem;
    margin: 0 4px;
    border-radius: 0.55rem;
  }
  .join-l .mark {
    margin-left: 0;
  }
  .join-r .mark {
    margin-right: 0;
  }
  .is-off .mark {
    margin: 0 auto;
  }
  .pct-ring,
  .pct-num {
    width: 2.4rem;
  }
  .pct-ring {
    height: 2.4rem;
  }
  .pct-num {
    font-size: 11px;
  }
}
</style>
