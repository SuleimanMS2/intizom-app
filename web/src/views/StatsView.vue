<script setup lang="ts">
import { CalendarDays, CircleCheck, Flame, ListChecks, Moon, Target, TrendingUp } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { Stats } from '@/api/types'
import FocusStatsSection from '@/components/FocusStatsSection.vue'
import StatsHeatmap from '@/components/StatsHeatmap.vue'
import ViewSwitch from '@/components/ViewSwitch.vue'
import { useViewMode } from '@/composables/useViewMode'
import { todayISO, weekdayIndex, weekdaysLong, weekdaysShort } from '@/lib/date'
import { colorOf } from '@/lib/habits'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'

const ui = useUi()
const auth = useAuth()
const cfg = useConfig()
const { t } = useI18n()
const today = todayISO()
const WEEKS = 16
const stats = ref<Stats | null>(null)
const loading = ref(true)

const tiles = computed(() => {
  const s = stats.value
  if (!s) return []
  return [
    { icon: Target, label: t('stats.today'), value: `${s.today_done}/${s.today_scheduled}`, hint: t('stats.todayHint') },
    { icon: Flame, label: t('stats.best'), value: `${s.best_streak}`, hint: t('stats.bestHint') },
    { icon: TrendingUp, label: t('stats.avg'), value: `${Math.round(s.avg_rate_30 * 100)}%`, hint: t('stats.avgHint') },
    auth.user?.prayer_mode
      ? { icon: Moon, label: t('stats.prayers'), value: `${s.prayers_done_7}/35`, hint: t('stats.prayersHint') }
      : { icon: CircleCheck, label: t('stats.total'), value: `${s.total_done}`, hint: t('stats.totalHint') },
  ]
})

// Kartalar yoki hisobot jadvali; keng ekranda butun kenglik
const { view, stage, morphing, setView } = useViewMode('stats')
ui.wide = true
onBeforeUnmount(() => (ui.wide = false))
const tileAttrs = (i: number) => ({
  'data-morph': `t${i}`,
  'data-morph-label': tiles.value[i]?.label ?? '',
  'data-morph-color': 'var(--primary)',
})
const habitAttrs = (h: Stats['habits'][number]) => ({
  'data-morph': `h${h.id}`,
  'data-morph-label': h.name,
  'data-morph-icon': h.icon,
  'data-morph-color': colorOf(h.color),
})

const bestDay = computed(() => {
  const w = stats.value?.weekdays ?? []
  const max = Math.max(...w, 0)
  return max > 0 ? weekdaysLong()[w.indexOf(max)] : null
})

const taskRate = computed(() => {
  const s = stats.value
  return s && s.tasks_total_30 ? Math.round((s.tasks_done_30 / s.tasks_total_30) * 100) : 0
})

onMounted(async () => {
  try {
    // Heatmap dushanbadan boshlansin
    const days = (WEEKS - 1) * 7 + weekdayIndex(today) + 1
    stats.value = await api<Stats>('/stats', { query: { today, days } })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-5">
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-extrabold tracking-tight sm:text-3xl">{{ t('stats.title') }}</h1>
        <p class="mt-1 text-sm text-muted">{{ t('stats.subtitle') }}</p>
      </div>
      <ViewSwitch :model-value="view" @update:model-value="setView" />
    </header>

    <div v-if="loading" class="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div v-for="i in 4" :key="i" class="h-28 animate-pulse rounded-[1.25rem] bg-surface-2" />
    </div>

    <template v-else-if="stats">
      <div v-if="!stats.habits_active" class="card px-6 py-10 text-center">
        <div class="text-4xl">📊</div>
        <p class="mt-3 font-bold">{{ t('stats.emptyTitle') }}</p>
        <p class="mt-1 text-sm text-muted">{{ t('stats.emptyText') }}</p>
        <RouterLink to="/habits" class="btn btn-soft mt-4">{{ t('stats.toHabits') }}</RouterLink>
      </div>

      <div v-else ref="stage" class="morph-stage space-y-5" :class="{ 'is-morphing': morphing }">
        <!-- ===== Kartalar ===== -->
        <template v-if="view === 'cards'">
          <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div v-for="(tile, i) in tiles" :key="tile.label" class="card animate-rise p-4" v-bind="tileAttrs(i)">
              <div class="flex items-center gap-2 text-muted">
                <component :is="tile.icon" class="size-4" />
                <span class="truncate text-xs font-semibold">{{ tile.label }}</span>
              </div>
              <p class="mt-2 text-3xl font-extrabold tabular-nums tracking-tight">{{ tile.value }}</p>
              <p class="text-xs text-muted">{{ tile.hint }}</p>
            </div>
          </div>

          <div class="grid gap-5 xl:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
            <StatsHeatmap :heatmap="stats.heatmap" :today="today" :weeks="WEEKS" />

            <!-- Hafta kunlari -->
            <section class="card p-4 sm:p-5">
              <h2 class="font-bold">{{ t('stats.byWeekday') }}</h2>
              <p class="mt-0.5 text-sm text-muted">
                <template v-if="bestDay">{{ t('stats.bestDay') }} <b class="text-ink">{{ bestDay }}</b></template>
                <template v-else>{{ t('stats.noData') }}</template>
              </p>
              <div class="mt-5 flex h-36 items-end gap-2">
                <div v-for="(r, i) in stats.weekdays" :key="i" class="flex h-full flex-1 flex-col items-center justify-end gap-1.5">
                  <span class="text-[11px] font-semibold tabular-nums text-muted">{{ Math.round(r * 100) }}%</span>
                  <div class="w-full flex-1 overflow-hidden rounded-lg bg-surface-2">
                    <div class="h-full w-full origin-bottom rounded-lg bg-primary transition-transform duration-700" :style="{ transform: `scaleY(${r})` }" />
                  </div>
                  <span class="text-xs font-bold text-muted">{{ weekdaysShort()[i] }}</span>
                </div>
              </div>
            </section>
          </div>

          <div class="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.7fr)]">
            <!-- Vazifalar -->
            <section class="card flex flex-col p-4 sm:p-5">
              <h2 class="font-bold">{{ t('stats.tasksTitle') }}</h2>
              <p class="mt-0.5 text-sm text-muted">{{ t('stats.tasksSub') }}</p>
              <div class="my-auto py-4">
                <p class="text-4xl font-extrabold tabular-nums">
                  {{ stats.tasks_done_30 }}<span class="text-xl text-muted"> / {{ stats.tasks_total_30 }}</span>
                </p>
                <div class="mt-3 h-2.5 overflow-hidden rounded-full bg-surface-2">
                  <div class="h-full rounded-full bg-accent transition-all duration-700" :style="{ width: `${taskRate}%` }" />
                </div>
                <p class="mt-2 text-sm text-muted">{{ t('stats.tasksRate', { p: taskRate }) }}</p>
              </div>
            </section>

            <!-- Har bir odat -->
            <section class="card p-4 sm:p-5">
              <h2 class="mb-4 font-bold">{{ t('stats.byHabit') }}</h2>
              <ul class="grid gap-x-6 gap-y-4 2xl:grid-cols-2">
                <li v-for="h in stats.habits" :key="h.id" :style="{ '--c': colorOf(h.color) }" v-bind="habitAttrs(h)">
                  <div class="flex items-center gap-3">
                    <span class="tint-soft grid size-9 shrink-0 place-items-center rounded-xl text-lg">{{ h.icon }}</span>
                    <div class="min-w-0 flex-1">
                      <div class="flex items-center justify-between gap-2">
                        <span class="truncate font-semibold">{{ h.name }}</span>
                        <span class="shrink-0 text-sm font-bold tabular-nums">{{ Math.round(h.rate_30 * 100) }}%</span>
                      </div>
                      <div class="mt-1.5 h-2 overflow-hidden rounded-full bg-surface-2">
                        <div class="tint-solid h-full rounded-full transition-all duration-700" :style="{ width: `${h.rate_30 * 100}%` }" />
                      </div>
                      <p class="mt-1 text-xs text-muted">
                        {{ t('stats.habitLine', { c: h.current_streak, b: h.best_streak, t: h.total_done }) }}
                      </p>
                    </div>
                  </div>
                </li>
              </ul>
            </section>
          </div>
        </template>

        <!-- ===== Ro'yxat: hisobot jadvali ===== -->
        <template v-else>
          <section class="card divide-y divide-line overflow-hidden">
            <div v-for="(tile, i) in tiles" :key="tile.label" class="sum-row" v-bind="tileAttrs(i)">
              <span class="sum-icon"><component :is="tile.icon" class="size-4" /></span>
              <span class="min-w-0 flex-1">
                <span class="block font-semibold">{{ tile.label }}</span>
                <span class="block text-xs text-muted">{{ tile.hint }}</span>
              </span>
              <span class="text-2xl font-extrabold tabular-nums tracking-tight">{{ tile.value }}</span>
            </div>
            <div class="sum-row">
              <span class="sum-icon"><ListChecks class="size-4" /></span>
              <span class="min-w-0 flex-1">
                <span class="block font-semibold">{{ t('stats.tasksTitle') }}</span>
                <span class="block text-xs text-muted">{{ t('stats.tasksRate', { p: taskRate }) }}</span>
              </span>
              <span class="text-2xl font-extrabold tabular-nums tracking-tight">{{ stats.tasks_done_30 }}<span class="text-base text-muted">/{{ stats.tasks_total_30 }}</span></span>
            </div>
            <div v-if="bestDay" class="sum-row">
              <span class="sum-icon"><CalendarDays class="size-4" /></span>
              <span class="min-w-0 flex-1 font-semibold">{{ t('stats.bestDay') }}</span>
              <span class="text-lg font-extrabold">{{ bestDay }}</span>
            </div>
          </section>

          <section class="card overflow-hidden">
            <h2 class="px-5 pb-2 pt-4 font-bold">{{ t('stats.byHabit') }}</h2>
            <div>
              <div class="ht-row ht-head">
                <span>{{ t('stats.colHabit') }}</span>
                <span class="text-right">{{ t('stats.colStreak') }}</span>
                <span class="text-right max-sm:hidden">{{ t('stats.colBest') }}</span>
                <span class="text-right max-sm:hidden">{{ t('stats.colTotal') }}</span>
                <span>{{ t('stats.col30') }}</span>
              </div>
              <div v-for="h in stats.habits" :key="h.id" class="ht-row" :style="{ '--c': colorOf(h.color) }" v-bind="habitAttrs(h)">
                <span class="flex min-w-0 items-center gap-2.5">
                  <span class="tint-soft grid size-8 shrink-0 place-items-center rounded-lg">{{ h.icon }}</span>
                  <span class="truncate font-semibold">{{ h.name }}</span>
                </span>
                <span class="text-right font-bold tabular-nums text-accent-ink">🔥 {{ h.current_streak }}</span>
                <span class="text-right tabular-nums text-muted max-sm:hidden">{{ h.best_streak }}</span>
                <span class="text-right tabular-nums text-muted max-sm:hidden">{{ h.total_done }}</span>
                <span class="flex items-center gap-2">
                  <span class="h-2 flex-1 overflow-hidden rounded-full bg-surface-2">
                    <span class="tint-solid block h-full rounded-full" :style="{ width: `${h.rate_30 * 100}%` }" />
                  </span>
                  <span class="w-10 text-right text-sm font-bold tabular-nums">{{ Math.round(h.rate_30 * 100) }}%</span>
                </span>
              </div>
            </div>
          </section>

          <StatsHeatmap :heatmap="stats.heatmap" :today="today" :weeks="WEEKS" />
        </template>
      </div>
    </template>

    <FocusStatsSection v-if="!loading && cfg.config.features.timer" />
  </div>
</template>

<style scoped>
.sum-row {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 0.85rem 1.25rem;
}
.sum-icon {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.1rem;
  height: 2.1rem;
  border-radius: 0.7rem;
  background: var(--primary-soft);
  color: var(--primary-strong);
}
.ht-row {
  display: grid;
  grid-template-columns: minmax(0, 2.2fr) 5rem 5rem 5rem minmax(8rem, 1.6fr);
  align-items: center;
  gap: 1rem;
  padding: 0.65rem 1.25rem;
  border-top: 1px solid var(--line);
}
.ht-head {
  padding-top: 0.4rem;
  padding-bottom: 0.4rem;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--muted);
}
@media (max-width: 639px) {
  .ht-row {
    grid-template-columns: minmax(0, 1fr) 3.5rem minmax(5.5rem, 0.8fr);
    gap: 0.75rem;
  }
}
</style>
