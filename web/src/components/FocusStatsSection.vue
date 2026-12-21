<script setup lang="ts">
import { CalendarDays, ChartColumn, Timer, TrendingUp } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api/client'
import type { FocusStats } from '@/api/types'
import { fromISO, todayISO, weekdaysShort } from '@/lib/date'

/** Statistika sahifasidagi "Fokus" bo'limi (pomodoro) */
const { t } = useI18n()
const today = todayISO()
const stats = ref<FocusStats | null>(null)
const failed = ref(false)

onMounted(async () => {
  try {
    stats.value = await api<FocusStats>('/focus/stats', { query: { today } })
  } catch {
    failed.value = true
  }
})

const tiles = computed(() => {
  const s = stats.value
  if (!s) return []
  return [
    { icon: Timer, label: t('focus.statToday'), value: s.today.count, hint: t('focus.minutesFocus', { m: s.today.minutes }) },
    { icon: TrendingUp, label: t('focus.statWeek'), value: s.week.count, hint: t('focus.minutesFocus', { m: s.week.minutes }) },
    { icon: ChartColumn, label: t('focus.statMonth'), value: s.month.count, hint: t('focus.minutesFocus', { m: s.month.minutes }) },
    { icon: CalendarDays, label: t('focus.statAvg'), value: s.avg_daily, hint: t('focus.perDay') },
  ]
})

const maxDay = computed(() => Math.max(1, ...(stats.value?.week_days.map((d) => d.count) ?? [])))

function when(iso: string): string {
  const d = new Date(iso)
  const time = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false })
  const day = new Date(d.getFullYear(), d.getMonth(), d.getDate())
  const diff = Math.round((fromISO(today).getTime() - day.getTime()) / 86_400_000)
  const prefix = diff === 0 ? t('common.today') : diff === 1 ? t('common.yesterday') : weekdaysShort()[(d.getDay() + 6) % 7]
  return `${prefix}, ${time}`
}
</script>

<template>
  <section v-if="stats && !failed" class="space-y-3">
    <div class="flex items-end justify-between gap-3 pt-2">
      <div>
        <h2 class="text-lg font-extrabold tracking-tight">{{ t('focus.statsTitle') }}</h2>
        <p class="text-sm text-muted">{{ t('focus.statsSubtitle') }}</p>
      </div>
      <RouterLink to="/focus" class="btn btn-soft shrink-0 px-3! py-1.5! text-sm">
        <Timer class="size-4" /> {{ t('focus.open') }}
      </RouterLink>
    </div>

    <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div v-for="tile in tiles" :key="tile.label" class="card p-4">
        <div class="flex items-center gap-2 text-muted">
          <component :is="tile.icon" class="size-4" />
          <span class="truncate text-xs font-semibold">{{ tile.label }}</span>
        </div>
        <p class="mt-2 text-3xl font-extrabold tabular-nums tracking-tight">{{ tile.value }}</p>
        <p class="text-xs text-muted">{{ tile.hint }}</p>
      </div>
    </div>

    <div class="grid gap-3 lg:grid-cols-2">
      <div class="card p-4 sm:p-5">
        <h3 class="font-bold">{{ t('focus.thisWeek') }}</h3>
        <div class="mt-5 flex h-32 items-end gap-2">
          <div v-for="(d, i) in stats.week_days" :key="d.date" class="flex h-full flex-1 flex-col items-center justify-end gap-1.5">
            <span class="text-[11px] font-semibold tabular-nums text-muted">{{ d.count || '' }}</span>
            <div class="w-full flex-1 overflow-hidden rounded-lg bg-surface-2" :title="t('focus.minutesFocus', { m: d.minutes })">
              <div
                class="h-full w-full origin-bottom rounded-lg bg-primary transition-transform duration-700"
                :style="{ transform: `scaleY(${d.count / maxDay})` }"
              />
            </div>
            <span class="text-xs font-bold" :class="d.date === today ? 'text-primary-strong' : 'text-muted'">{{ weekdaysShort()[i] }}</span>
          </div>
        </div>
      </div>

      <div class="card p-4 sm:p-5">
        <h3 class="font-bold">{{ t('focus.recent') }}</h3>
        <p v-if="!stats.recent.length" class="py-8 text-center text-sm text-muted">{{ t('focus.noSessions') }}</p>
        <ul v-else class="mt-2 divide-y divide-line">
          <li v-for="s in stats.recent.slice(0, 6)" :key="s.id" class="flex items-center gap-3 py-2.5 text-sm">
            <span class="grid size-8 shrink-0 place-items-center rounded-full bg-primary-soft text-primary-strong">
              <Timer class="size-4" />
            </span>
            <span class="min-w-0 flex-1">
              <span class="block truncate font-semibold">{{ s.label || t('focus.modeFocus') }}</span>
              <span class="block text-xs text-muted">{{ when(s.started_at) }}</span>
            </span>
            <span class="shrink-0 font-semibold tabular-nums text-muted">{{ t('duration.m', { n: s.minutes }) }}</span>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>
