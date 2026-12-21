<script setup lang="ts">
import { Plus, Sparkles } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { DaySummary, Habit, Prayer, PrayerDay, Task } from '@/api/types'
import CollapseBox from '@/components/CollapseBox.vue'
import ConfettiBurst from '@/components/ConfettiBurst.vue'
import HabitForm from '@/components/HabitForm.vue'
import HabitRow from '@/components/HabitRow.vue'
import HabitTile from '@/components/HabitTile.vue'
import PrayerArc from '@/components/PrayerArc.vue'
import QazaEntry from '@/components/QazaEntry.vue'
import ProgressRing from '@/components/ProgressRing.vue'
import TaskList from '@/components/TaskList.vue'
import TipCarousel from '@/components/TipCarousel.vue'
import ViewSwitch from '@/components/ViewSwitch.vue'
import WeekStrip from '@/components/WeekStrip.vue'
import { useViewMode, type ViewMode } from '@/composables/useViewMode'
import { formatLong, greeting, relativeLabel, todayISO } from '@/lib/date'
import { colorOf, HABIT_COLORS, templates, timeOfDay, type Template } from '@/lib/habits'
import { afterLabel, isPrayer, PERIOD_TO_PRAYER, planTimes, PRAYER_TO_PERIOD, PRAYERS } from '@/lib/prayer'
import { DATA_CHANGED } from '@/lib/reminderBus'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'

const auth = useAuth()
const ui = useUi()
const { t, locale } = useI18n()

const today = ref(todayISO())
const selected = ref(today.value)
const habits = ref<Habit[]>([])
const tasks = ref<Task[]>([])
const marks = ref<Record<string, DaySummary>>({})
const markRange = ref<[string, string] | null>(null)
const loading = ref(true)
const formOpen = ref(false)
const editing = ref<Habit | null>(null)
const confetti = ref<InstanceType<typeof ConfettiBurst> | null>(null)
const prayerDay = ref<PrayerDay | null>(null)
let requestSeq = 0

// Odatlar: ixcham plitkalar yoki ro'yxat; keng ekranda sahifa ikki ustunli
// Uch rejim: Oddiy (bir ustun, standart), Kartalar va Ro'yxat (keng ekranda ikki ustun)
const layout = ref<HTMLElement | null>(null)
const TODAY_MODES: ViewMode[] = ['classic', 'cards', 'list']
const { view, stage, morphing, setView } = useViewMode('today-layout', {
  allowed: TODAY_MODES,
  initial: 'classic',
  layout,
  onChange: (v) => (ui.wide = v !== 'classic'),
})
ui.wide = view.value !== 'classic'
onBeforeUnmount(() => (ui.wide = false))
const morphAttrs = (h: Habit) => ({
  'data-morph': `h${h.id}`,
  'data-morph-label': h.name,
  'data-morph-icon': h.icon,
  'data-morph-color': colorOf(h.color),
})

// Admin "Namoz" bo'limini o'chirgan bo'lsa — namoz rejimi ko'rinmaydi
const cfg = useConfig()
const prayerMode = computed(() => !!auth.user?.prayer_mode && cfg.config.features.prayer)

const isFuture = computed(() => selected.value > today.value)
const scheduled = computed(() => habits.value.filter((h) => h.scheduled))
const doneCount = computed(() => scheduled.value.filter((h) => h.done).length)
const progress = computed(() => (scheduled.value.length ? doneCount.value / scheduled.value.length : 0))

interface Group {
  key: string
  label: string
  emoji: string
  time?: string
  items: Habit[]
}

// Namoz rejimida odatlar namozlar ostida, aks holda kun qismlari bo'yicha
const groups = computed<Group[]>(() => {
  void locale.value
  const list = scheduled.value
  if (prayerMode.value) {
    const anchor = (h: Habit): Prayer | 'anytime' =>
      isPrayer(h.time_of_day) ? h.time_of_day : (PERIOD_TO_PRAYER[h.time_of_day] ?? 'anytime')
    const friday = !!prayerDay.value?.is_friday
    return [
      ...PRAYERS.map((p) => ({
        key: p.key,
        label: afterLabel(p.key, friday),
        emoji: p.emoji,
        time: prayerDay.value ? planTimes(prayerDay.value)[p.key] : undefined,
        items: list.filter((h) => anchor(h) === p.key),
      })),
      { key: 'anytime', label: t('common.anytime'), emoji: '✨', items: list.filter((h) => anchor(h) === 'anytime') },
    ].filter((g) => g.items.length)
  }
  const period = (h: Habit) => (isPrayer(h.time_of_day) ? PRAYER_TO_PERIOD[h.time_of_day] : h.time_of_day)
  return timeOfDay()
    .map((p) => ({ ...p, items: list.filter((h) => period(h) === p.key) }))
    .filter((g) => g.items.length)
})
const restDay = computed(() => habits.value.length > 0 && scheduled.value.length === 0)
const firstName = computed(() => auth.user?.name.split(' ')[0] ?? '')
const ideas = computed(() => {
  void locale.value
  return templates().slice(0, 6)
})

const message = computed(() => {
  if (isFuture.value) return t('today.msgFuture')
  const p = progress.value
  if (!habits.value.length) return t('today.msgNoHabits')
  if (!scheduled.value.length) return t('today.msgRest')
  if (p === 0) return t('today.msg0')
  if (p < 0.5) return t('today.msgHalf')
  if (p < 1) return t('today.msgAlmost')
  return t('today.msgDone')
})

async function loadDay() {
  const seq = ++requestSeq
  try {
    const [h, tk, p] = await Promise.all([
      api<Habit[]>('/habits', { query: { date: selected.value, today: today.value } }),
      api<Task[]>('/tasks', { query: { date: selected.value } }),
      prayerMode.value ? api<PrayerDay>('/prayer/day', { query: { date: selected.value } }) : Promise.resolve(null),
    ])
    if (seq !== requestSeq) return
    habits.value = h
    tasks.value = tk
    prayerDay.value = p
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    if (seq === requestSeq) loading.value = false
  }
}

/** Kalendarda ko'rinib turgan kunlar uchun vazifa nuqtalari */
async function loadMarks(start?: string, end?: string) {
  if (start && end) markRange.value = [start, end]
  if (!markRange.value) return
  const [s, e] = markRange.value
  try {
    const list = await api<DaySummary[]>('/tasks/summary', { query: { start: s, end: e } })
    const next: Record<string, DaySummary> = {}
    for (const [k, v] of Object.entries(marks.value)) if (k < s || k > e) next[k] = v
    for (const d of list) next[d.date] = d
    marks.value = next
  } catch {
    /* nuqtalar ikkinchi darajali */
  }
}

async function toggle(h: Habit) {
  if (isFuture.value) return
  const idx = habits.value.findIndex((x) => x.id === h.id)
  if (idx < 0) return
  const willBeDone = !h.done
  habits.value[idx] = { ...h, done: willBeDone }
  if (willBeDone) navigator.vibrate?.(10)
  try {
    const updated = await api<Habit>(`/habits/${h.id}/logs/${selected.value}`, {
      method: willBeDone ? 'PUT' : 'DELETE',
      query: { today: today.value },
    })
    habits.value = habits.value.map((x) => (x.id === updated.id ? updated : x))
    if (willBeDone && progress.value === 1) {
      confetti.value?.fire()
      ui.toast(selected.value === today.value ? t('today.allDoneToday') : t('today.allDoneDay'))
    }
  } catch (e) {
    habits.value = habits.value.map((x) => (x.id === h.id ? h : x))
    ui.toast(errorMessage(e), 'error')
  }
}

async function togglePrayer(prayer: Prayer) {
  const day = prayerDay.value
  if (!day) return
  const wasDone = day.done.includes(prayer)
  const before = day.done
  day.done = wasDone ? day.done.filter((p) => p !== prayer) : [...day.done, prayer]
  if (!wasDone) navigator.vibrate?.(10)
  try {
    await api(`/prayer/logs/${day.date}/${prayer}`, { method: wasDone ? 'DELETE' : 'PUT' })
    if (!wasDone && day.done.length === 5) {
      confetti.value?.fire()
      ui.toast(t('today.prayersDone'))
    }
  } catch (e) {
    day.done = before
    ui.toast(errorMessage(e), 'error')
  }
}

function openNew() {
  editing.value = null
  formOpen.value = true
}

async function quickAdd(tpl: Template) {
  try {
    const time_of_day = prayerMode.value ? (PERIOD_TO_PRAYER[tpl.time_of_day] ?? tpl.time_of_day) : tpl.time_of_day
    await api('/habits', { method: 'POST', body: { ...tpl, time_of_day, start_date: today.value } })
    ui.toast(t('today.templateAdded', { name: tpl.name }))
    loadDay()
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

function openEdit(h: Habit) {
  editing.value = h
  formOpen.value = true
}

// Ilova yarim tundan keyin ham ochiq qolsa, "bugun"ni yangilash
function onVisible() {
  if (document.visibilityState !== 'visible') return
  const now = todayISO()
  if (now !== today.value) {
    if (selected.value === today.value) selected.value = now
    today.value = now
  }
  loadDay()
}

watch(selected, loadDay)
watch(prayerMode, loadDay)
// Eslatma bannerida belgilansa — kun ma'lumotini yangilash
function onDataChanged() {
  loadDay()
  loadMarks()
}

onMounted(() => {
  loadDay()
  document.addEventListener('visibilitychange', onVisible)
  window.addEventListener(DATA_CHANGED, onDataChanged)
})
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', onVisible)
  window.removeEventListener(DATA_CHANGED, onDataChanged)
})
</script>

<template>
  <div class="space-y-5">
    <header class="flex items-start justify-between gap-4">
      <div class="min-w-0">
        <p class="text-sm font-semibold text-muted">{{ formatLong(today) }}</p>
        <h1 class="mt-1 text-2xl font-extrabold tracking-tight sm:text-3xl">
          {{ greeting() }}{{ firstName ? `, ${firstName}` : '' }} 👋
        </h1>
      </div>
      <div class="flex shrink-0 items-center gap-2">
        <ViewSwitch class="max-sm:hidden" :modes="TODAY_MODES" :model-value="view" @update:model-value="setView" />
        <button class="btn btn-primary shrink-0 max-sm:size-11 max-sm:p-0!" :aria-label="t('today.newHabit')" @click="openNew()">
          <Plus class="size-5" />
          <span class="max-sm:hidden">{{ t('today.newHabit') }}</span>
        </button>
      </div>
    </header>

    <RouterLink
      v-if="auth.user?.identity"
      to="/profile"
      class="flex items-center gap-3 rounded-2xl border border-primary/20 bg-primary-soft/60 px-4 py-3 transition hover:bg-primary-soft"
    >
      <Sparkles class="size-5 shrink-0 text-primary-strong" />
      <p class="text-sm font-medium"><span class="text-muted">{{ t('today.me') }}</span>{{ auth.user.identity }}</p>
    </RouterLink>

    <div ref="layout" class="today-grid" :class="{ 'two-col': view !== 'classic' }">
    <!-- Chap ustun: kalendar, namoz, kunlik progress -->
    <div class="today-side">
    <WeekStrip data-flip="week" v-model="selected" :today="today" :marks="marks" @range="loadMarks" />

    <!-- Namoz rejimi: karta silliq ochiladi (space-y oralig'i ichki padding orqali) -->
    <CollapseBox data-flip="prayer" :open="prayerMode && !!prayerDay" :class="{ 'mt-0!': !(prayerMode && prayerDay) }">
      <div>
        <PrayerArc
          v-if="prayerDay"
          :day="prayerDay"
          :is-today="selected === today"
          :is-future="isFuture"
          @toggle="togglePrayer"
        />
        <QazaEntry v-if="prayerMode" class="mt-3" />
      </div>
    </CollapseBox>

    <!-- Kunlik progress -->
    <section data-flip="progress" class="card flex items-center gap-5 p-5">
      <ProgressRing :value="progress" :size="88" :stroke="9">
        <span class="text-xl font-extrabold tabular-nums">{{ Math.round(progress * 100) }}%</span>
      </ProgressRing>
      <div v-if="loading" class="flex-1 space-y-2" :aria-label="t('common.loading')">
        <div class="h-3.5 w-16 animate-pulse rounded bg-surface-2" />
        <div class="h-5 w-44 animate-pulse rounded bg-surface-2" />
        <div class="h-3.5 w-36 animate-pulse rounded bg-surface-2" />
      </div>
      <div v-else class="min-w-0">
        <p class="text-sm font-semibold text-muted">{{ relativeLabel(selected, today) }}</p>
        <p class="mt-0.5 text-lg font-bold">
          <template v-if="scheduled.length">{{ t('today.habitsDone', { done: doneCount, total: scheduled.length }) }}</template>
          <template v-else>{{ t('today.noneScheduled') }}</template>
        </p>
        <p class="mt-1 text-sm text-muted">{{ message }}</p>
      </div>
    </section>

    <!-- Telefonda "Bugungi fikr" (kompyuterda chap panelda) -->
    <TipCarousel class="lg:hidden" />
    </div>

    <!-- O'ng ustun: odatlar (kartalar yoki ro'yxat) va kun rejasi -->
    <div class="today-main">
    <!-- Telefonda: ko'rinish almashtirgichi odatlar tepasida, to'liq kenglikda -->
    <ViewSwitch class="mobile-switch sm:hidden" :modes="TODAY_MODES" :model-value="view" @update:model-value="setView" />

    <!-- Odatlar -->
    <section>
      <div v-if="loading" class="space-y-2">
        <div v-for="i in 3" :key="i" class="h-[74px] animate-pulse rounded-2xl bg-surface-2" />
      </div>

      <div v-else-if="!habits.length" class="card p-6 text-center sm:p-8">
        <div class="text-5xl">🌱</div>
        <h2 class="mt-3 text-lg font-bold">{{ t('today.emptyTitle') }}</h2>
        <p class="mx-auto mt-1 max-w-sm text-sm text-muted">{{ t('today.emptyText') }}</p>
        <div class="mt-5 flex flex-wrap justify-center gap-2">
          <button
            v-for="tpl in ideas"
            :key="tpl.name"
            class="tint-soft flex items-center gap-1.5 rounded-full border border-transparent px-3.5 py-2 text-sm font-semibold transition hover:tint-border"
            :style="{ '--c': HABIT_COLORS[tpl.color] }"
            @click="quickAdd(tpl)"
          >
            <span>{{ tpl.icon }}</span>{{ tpl.name }}
          </button>
        </div>
        <button class="btn btn-soft mt-4" @click="openNew()"><Plus class="size-4" /> {{ t('today.createOwn') }}</button>
      </div>

      <div v-else-if="restDay" class="card px-5 py-6 text-center text-sm text-muted">{{ t('today.restDay') }}</div>

      <div v-else ref="stage" class="morph-stage" :class="[view === 'cards' ? 'groups-grid' : 'space-y-5', { 'is-morphing': morphing }]">
        <div v-for="g in groups" :key="g.key">
          <h3 class="mb-2 flex items-center gap-2 px-1 text-sm font-bold text-muted">
            <span>{{ g.emoji }}</span>{{ g.label }}
            <span v-if="g.time" class="rounded-md bg-surface-2 px-1.5 py-0.5 text-xs tabular-nums">{{ g.time }}</span>
          </h3>
          <div v-if="view === 'cards'" class="tiles">
            <HabitTile
              v-for="h in g.items"
              :key="h.id"
              :habit="h"
              :disabled="isFuture"
              v-bind="morphAttrs(h)"
              @toggle="toggle(h)"
              @edit="openEdit(h)"
            />
          </div>
          <div v-else class="space-y-2">
            <HabitRow
              v-for="h in g.items"
              :key="h.id"
              :habit="h"
              :disabled="isFuture"
              v-bind="morphAttrs(h)"
              @toggle="toggle(h)"
              @edit="openEdit(h)"
            />
          </div>
        </div>
      </div>
    </section>

    <TaskList
      data-flip="tasks"
      v-model:tasks="tasks"
      :date="selected"
      :prayer-day="prayerMode ? prayerDay : null"
      @changed="loadMarks()"
    />
    </div>
    </div>

    <HabitForm :open="formOpen" :habit="editing" :today="today" @close="formOpen = false" @saved="loadDay" />
    <ConfettiBurst ref="confetti" />
  </div>
</template>

<style scoped>
.tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr));
  gap: 0.6rem;
}
.today-side,
.today-main {
  min-width: 0;
}
.mobile-switch {
  display: flex;
  width: 100%;
}
.mobile-switch :deep(button) {
  flex: 1;
  justify-content: center;
}
@media (min-width: 640px) {
  .mobile-switch {
    display: none;
  }
}
/* Ichidagi bloklar orasida bir xil oraliq (yopiq namoz bloki joy egallamaydi) */
.today-side > * + *,
.today-main > * + * {
  margin-top: 1.25rem;
}
.today-grid {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}
/* Kartalar: har guruh o'z ustunida, plitkalar bir xil o'lchamda */
.groups-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 19rem), 1fr));
  align-items: start;
  gap: 1.25rem;
}
.tiles {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
/* Keng ekranda: chapda kun, o'ngda odatlar va vazifalar — kamroq aylantirish */
@media (min-width: 1200px) {
  .today-grid.two-col {
    display: grid;
    grid-template-columns: minmax(22rem, 26rem) minmax(0, 1fr);
    align-items: start;
    gap: 1.5rem;
  }
}
</style>
