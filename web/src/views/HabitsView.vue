<script setup lang="ts">
import { Flame, Plus, Trophy } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { Habit } from '@/api/types'
import HabitForm from '@/components/HabitForm.vue'
import HabitMonthList from '@/components/HabitMonthList.vue'
import ViewSwitch from '@/components/ViewSwitch.vue'
import { useViewMode } from '@/composables/useViewMode'
import { addDays, daysLabel, formatDay, todayISO, weekdayIndex } from '@/lib/date'
import { colorOf, timeLabel } from '@/lib/habits'
import { useUi } from '@/stores/ui'

const ui = useUi()
const { t } = useI18n()
const today = todayISO()
const habits = ref<Habit[]>([])
const loading = ref(true)
const tab = ref<'active' | 'archived'>('active')
const formOpen = ref(false)
const editing = ref<Habit | null>(null)

const visible = computed(() => habits.value.filter((h) => h.archived === (tab.value === 'archived')))
const archivedCount = computed(() => habits.value.filter((h) => h.archived).length)
const tabs = computed(() => [
  { key: 'active' as const, label: t('habits.active') },
  { key: 'archived' as const, label: `${t('habits.archive')}${archivedCount.value ? ` (${archivedCount.value})` : ''}` },
])

// So'nggi 4 hafta: dushanbadan boshlanadigan 28 kunlik katak
const gridStart = addDays(today, -weekdayIndex(today) - 21)
const gridDays = Array.from({ length: 28 }, (_, i) => addDays(gridStart, i))

function cellState(h: Habit, iso: string): 'done' | 'missed' | 'off' | 'future' {
  if (iso > today) return 'future'
  if (h.recent.includes(iso)) return 'done'
  if (iso < h.start_date || !h.days.includes(weekdayIndex(iso)) || iso === today) return 'off'
  return 'missed'
}


async function load() {
  try {
    habits.value = await api<Habit[]>('/habits', { query: { include_archived: true, today } })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    loading.value = false
  }
}

// Ko'rinish: standart — oylik ro'yxat (e'tiborni tortadi); kartalar ham tanlanishi mumkin.
// Ro'yxatda sahifa butun kenglikni oladi — lekin odat bo'lmasa, bo'sh holat oddiy kenglikda qolsin.
const { view, stage, morphing, setView } = useViewMode('habits', { initial: 'list' })
watchEffect(() => (ui.wide = view.value === 'list' && (loading.value || visible.value.length > 0)))
onBeforeUnmount(() => (ui.wide = false))

function onUpdated(h: Habit) {
  habits.value = habits.value.map((x) => (x.id === h.id ? h : x))
}

function openNew() {
  editing.value = null
  formOpen.value = true
}
function openEdit(h: Habit) {
  editing.value = h
  formOpen.value = true
}

onMounted(load)
</script>

<template>
  <div class="space-y-5">
    <header class="flex items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-extrabold tracking-tight sm:text-3xl">{{ t('habits.title') }}</h1>
        <p class="mt-1 text-sm text-muted">{{ t('habits.subtitle') }}</p>
      </div>
      <button class="btn btn-primary shrink-0 max-sm:size-11 max-sm:p-0!" :aria-label="t('today.newHabit')" @click="openNew">
        <Plus class="size-5" /><span class="max-sm:hidden">{{ t('today.newHabit') }}</span>
      </button>
    </header>

    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="inline-flex rounded-2xl bg-surface-2 p-1" role="tablist">
        <button
          v-for="tb in tabs"
          :key="tb.key"
          role="tab"
          :aria-selected="tab === tb.key"
          class="rounded-xl px-4 py-1.5 text-sm font-semibold transition"
          :class="tab === tb.key ? 'bg-surface text-ink shadow-soft' : 'text-muted hover:text-ink'"
          @click="tab = tb.key"
        >
          {{ tb.label }}
        </button>
      </div>

      <ViewSwitch :model-value="view" @update:model-value="setView" />
    </div>

    <div v-if="loading" class="grid gap-3 sm:grid-cols-2">
      <div v-for="i in 4" :key="i" class="h-56 animate-pulse rounded-[1.25rem] bg-surface-2" />
    </div>

    <div v-else-if="!visible.length" class="card px-6 py-10 text-center">
      <div class="text-4xl">{{ tab === 'active' ? '🌿' : '📦' }}</div>
      <p class="mt-3 font-bold">{{ tab === 'active' ? t('habits.emptyActive') : t('habits.emptyArchive') }}</p>
      <p class="mt-1 text-sm text-muted">
        {{ tab === 'active' ? t('habits.emptyActiveText') : t('habits.emptyArchiveText') }}
      </p>
      <button v-if="tab === 'active'" class="btn btn-soft mt-4" @click="openNew"><Plus class="size-4" /> {{ t('habits.add') }}</button>
    </div>

    <div v-else ref="stage" class="morph-stage" :class="{ 'is-morphing': morphing }">
    <HabitMonthList
      v-if="view === 'list'"
      :habits="visible"
      :today="today"
      :readonly="tab === 'archived'"
      @updated="onUpdated"
      @open="openEdit"
    />

    <TransitionGroup v-else tag="div" name="list" class="relative grid gap-3 sm:grid-cols-2">
      <button
        v-for="h in visible"
        :key="h.id"
        :data-morph="`h${h.id}`"
        :data-morph-label="h.name"
        :data-morph-icon="h.icon"
        :data-morph-color="colorOf(h.color)"
        class="card group flex flex-col p-4 text-left transition hover:-translate-y-0.5 hover:shadow-float"
        :class="h.archived ? 'opacity-70' : ''"
        :style="{ '--c': colorOf(h.color) }"
        @click="openEdit(h)"
      >
        <div class="flex items-start gap-3">
          <span class="tint-soft grid size-12 shrink-0 place-items-center rounded-2xl text-2xl">{{ h.icon }}</span>
          <div class="min-w-0 flex-1">
            <p class="truncate font-bold">{{ h.name }}</p>
            <p class="mt-0.5 text-xs font-medium text-muted">
              {{ timeLabel(h.time_of_day).emoji }} {{ timeLabel(h.time_of_day).label }} · {{ daysLabel(h.days) }}
            </p>
          </div>
        </div>

        <p v-if="h.cue" class="mt-3 line-clamp-1 text-sm text-muted">📍 {{ h.cue }}</p>

        <div class="mt-4 grid max-w-52 grid-cols-7 gap-1" aria-hidden="true">
          <span
            v-for="iso in gridDays"
            :key="iso"
            class="aspect-square rounded-[5px]"
            :class="{
              'tint-solid': cellState(h, iso) === 'done',
              'bg-surface-2': cellState(h, iso) === 'off',
              'border border-dashed border-line': cellState(h, iso) === 'missed',
              'bg-surface-2/40': cellState(h, iso) === 'future',
              'ring-2 ring-ink/20 ring-offset-1 ring-offset-surface': iso === today,
            }"
            :title="formatDay(iso)"
          />
        </div>

        <div class="mt-4 flex items-center gap-4 text-sm">
          <span class="flex items-center gap-1 font-bold text-accent-ink" :title="t('habits.current')">
            <Flame class="size-4" />{{ t('habits.streakDays', h.current_streak) }}
          </span>
          <span class="flex items-center gap-1 text-muted" :title="t('habits.best')">
            <Trophy class="size-4" />{{ h.best_streak }}
          </span>
          <span class="ml-auto font-semibold tabular-nums text-muted" :title="t('habits.last30')">{{ Math.round(h.rate_30 * 100) }}%</span>
        </div>
        <div class="mt-1.5 h-1.5 overflow-hidden rounded-full bg-surface-2">
          <div class="tint-solid h-full rounded-full transition-all duration-700" :style="{ width: `${h.rate_30 * 100}%` }" />
        </div>
      </button>
    </TransitionGroup>
    </div>

    <HabitForm :open="formOpen" :habit="editing" :today="today" @close="formOpen = false" @saved="load" />
  </div>
</template>
