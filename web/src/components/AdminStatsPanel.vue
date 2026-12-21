<script setup lang="ts">
/**
 * Admin panel → Statistika: hozir ilovadagilar, bugun, foydalanuvchilar, kunlik faollik,
 * bo'limlardan foydalanish va so'nggi ro'yxatdan o'tganlar (7 / 30 / 90 kun).
 */
import { RefreshCw } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { AdminAnalytics, AdminCount, AdminRange } from '@/api/types'
import AdminBarList from '@/components/AdminBarList.vue'
import AdminDailyChart from '@/components/AdminDailyChart.vue'
import { locale } from '@/i18n'
import { formatDay, formatLong, toISO } from '@/lib/date'
import { formatUpdated } from '@/lib/notes'
import { useUi } from '@/stores/ui'

const { t } = useI18n()
const ui = useUi()

const RANGES: AdminRange[] = [7, 30, 90]
const range = ref<AdminRange>(30)
const s = ref<AdminAnalytics | null>(null)
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    s.value = await api<AdminAnalytics>('/admin/analytics', { query: { range: range.value } })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    loading.value = false
  }
}
function pick(r: AdminRange) {
  if (r === range.value) return
  range.value = r
  load()
}
onMounted(load)
defineExpose({ load })

const LANG: Record<string, string> = { uz: 'uz-Latn', kr: 'uz-Cyrl', ru: 'ru', en: 'en' }
const num = computed(() => new Intl.NumberFormat(LANG[locale()] ?? 'uz'))
const fmt = (n: number) => num.value.format(n)
const days = computed(() => t('admin.st.days', { n: range.value }))
function hours(min: number) {
  const h = Math.floor(min / 60)
  return h ? t('admin.st.hm', { h: fmt(h), m: min % 60 }) : t('admin.st.m', { m: min })
}
const day = (iso: string) => formatDay(toISO(new Date(iso)))

const featureLabel = (c: AdminCount) => t(`admin.st.feature.${c.key}`)
const userLabel = (c: AdminCount) => c.label || `#${c.key}`
const regionLabel = (c: AdminCount) => t(`regions.${c.key}`)

const userTiles = computed(() => {
  const v = s.value
  if (!v) return []
  return [
    { label: t('admin.st.usersTotal'), value: fmt(v.users_total), strong: true },
    { label: t('admin.st.usersNew', { days: days.value }), value: fmt(v.users_new) },
    { label: t('admin.st.usersActive', { days: days.value }), value: fmt(v.users_active), hint: t('admin.st.usersActiveHint') },
    { label: t('admin.st.wau'), value: fmt(v.wau), hint: t('admin.st.seenHint') },
    { label: t('admin.st.mau'), value: fmt(v.mau), hint: t('admin.st.seenHint') },
    { label: t('admin.st.blocked'), value: fmt(v.blocked) },
  ]
})

const usageTiles = computed(() => {
  const u = s.value?.usage
  if (!u) return []
  return [
    { emoji: '🌱', label: t('admin.st.habitCheckins'), value: fmt(u.habit_checkins), hint: t('admin.st.habitsActive', { n: fmt(u.habits_active) }) },
    { emoji: '📝', label: t('admin.st.tasksCreated'), value: fmt(u.tasks_created), hint: t('admin.st.tasksDone', { n: fmt(u.tasks_done) }) },
    { emoji: '⏱️', label: t('admin.st.focusSessions'), value: fmt(u.focus_sessions), hint: hours(u.focus_minutes) },
    { emoji: '💰', label: t('admin.st.financeEntries'), value: fmt(u.finance_entries) },
    { emoji: '🗒️', label: t('admin.st.notesCreated'), value: fmt(u.notes_created), hint: t('admin.st.total', { n: fmt(u.notes_total) }) },
    { emoji: '🕌', label: t('admin.st.prayersMarked'), value: fmt(u.prayers_marked), hint: t('admin.st.prayerUsers', { n: fmt(u.prayer_mode_users) }) },
    { emoji: '📿', label: t('admin.st.qazaDone'), value: fmt(u.qaza_done) },
    { emoji: '💬', label: t('admin.st.feedback'), value: fmt(u.feedback_period), hint: t('admin.st.feedbackHint', { n: fmt(u.feedback_new), m: fmt(u.feedback_total) }) },
  ]
})
</script>

<template>
  <section class="space-y-8">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <p class="text-sm font-medium text-muted">{{ s ? formatLong(s.today) : '' }}</p>
      <div class="flex items-center gap-2">
        <div class="inline-flex rounded-2xl bg-surface-2 p-1 text-sm font-semibold" role="radiogroup" :aria-label="t('admin.st.range')">
          <button
            v-for="r in RANGES"
            :key="r"
            role="radio"
            :aria-checked="r === range"
            class="rounded-xl px-3 py-1.5 transition"
            :class="r === range ? 'bg-primary text-on-primary shadow-soft' : 'text-muted hover:text-ink'"
            @click="pick(r)"
          >
            {{ t('admin.st.days', { n: r }) }}
          </button>
        </div>
        <button class="icon-btn" :aria-label="t('admin.st.refresh')" :disabled="loading" @click="load">
          <RefreshCw class="size-4" :class="loading ? 'animate-spin' : ''" />
        </button>
      </div>
    </div>

    <div v-if="!s" class="space-y-4" aria-busy="true">
      <div class="grid gap-4 lg:grid-cols-3">
        <div class="h-36 animate-pulse rounded-[1.25rem] bg-surface-2" />
        <div class="h-36 animate-pulse rounded-[1.25rem] bg-surface-2 lg:col-span-2" />
      </div>
      <div class="h-72 animate-pulse rounded-[1.25rem] bg-surface-2" />
    </div>

    <template v-else>
      <!-- Hozir va bugun -->
      <div class="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
        <div class="card flex flex-col justify-between gap-3 p-5">
          <p class="flex items-center gap-2 text-sm font-semibold text-muted">
            <span class="relative flex size-2.5" aria-hidden="true">
              <span v-if="s.online" class="absolute inset-0 animate-ping rounded-full bg-primary opacity-60" />
              <span class="relative size-2.5 rounded-full" :class="s.online ? 'bg-primary' : 'bg-line'" />
            </span>
            {{ t('admin.st.online') }}
          </p>
          <p class="text-6xl font-extrabold tracking-tight text-primary-strong tabular-nums">{{ fmt(s.online) }}</p>
          <p class="text-xs text-muted">{{ t('admin.st.onlineHint') }}</p>
        </div>
        <div class="space-y-3">
          <h2 class="text-lg font-bold">{{ t('admin.st.todayTitle') }}</h2>
          <dl class="grid grid-cols-3 gap-2 sm:gap-3">
            <div v-for="tile in [
              { label: t('admin.st.todaySeen'), value: s.today_seen },
              { label: t('admin.st.todaySignups'), value: s.today_signups },
              { label: t('admin.st.todayActions'), value: s.today_actions },
            ]" :key="tile.label" class="card flex flex-col gap-1 p-3 sm:p-4">
              <dt class="text-xs font-semibold text-muted sm:text-sm">{{ tile.label }}</dt>
              <dd class="text-2xl font-extrabold tracking-tight tabular-nums sm:text-3xl">{{ fmt(tile.value) }}</dd>
            </div>
          </dl>
        </div>
      </div>

      <!-- Foydalanuvchilar -->
      <div class="space-y-3">
        <h2 class="text-lg font-bold">{{ t('admin.st.usersTitle') }}</h2>
        <dl class="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
          <div v-for="tile in userTiles" :key="tile.label" class="card flex flex-col gap-1 p-3 sm:p-4">
            <dt class="text-xs font-semibold text-muted sm:text-sm">{{ tile.label }}</dt>
            <dd class="text-2xl font-extrabold tracking-tight tabular-nums sm:text-3xl" :class="tile.strong ? 'text-primary-strong' : ''">
              {{ tile.value }}
            </dd>
            <p v-if="tile.hint" class="text-xs text-muted">{{ tile.hint }}</p>
          </div>
        </dl>
      </div>

      <!-- Kunlik faollik -->
      <div class="space-y-3">
        <h2 class="text-lg font-bold">{{ t('admin.st.activityTitle', { days }) }}</h2>
        <div class="card space-y-3 p-5">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <h3 class="font-bold">{{ t('admin.st.chartTitle') }}</h3>
            <p class="text-xs text-muted">{{ t('admin.st.actionsTotal', { n: fmt(s.actions) }) }}</p>
          </div>
          <AdminDailyChart :key="s.range" :days="s.days" :fmt="fmt" />
        </div>
      </div>

      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <AdminBarList
          :title="t('admin.st.featuresTitle')"
          :hint="t('admin.st.usersUnit')"
          :items="s.features"
          :label="featureLabel"
          :fmt="fmt"
          :empty="t('admin.st.noData')"
        />
        <AdminBarList
          :title="t('admin.st.topUsersTitle')"
          :hint="t('admin.st.actionsUnit')"
          :items="s.top_users"
          :label="userLabel"
          :fmt="fmt"
          :empty="t('admin.st.noData')"
        />
        <AdminBarList
          :title="t('admin.st.regionsTitle')"
          :hint="t('admin.st.usersUnit')"
          :items="s.regions"
          :label="regionLabel"
          :fmt="fmt"
          :empty="t('admin.st.noData')"
        />
      </div>

      <!-- Bo'limlardan foydalanish -->
      <div class="space-y-3">
        <h2 class="text-lg font-bold">{{ t('admin.st.usageTitle', { days }) }}</h2>
        <dl class="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <div v-for="tile in usageTiles" :key="tile.label" class="card flex flex-col gap-1 p-3 sm:p-4">
            <dt class="text-xs font-semibold text-muted sm:text-sm">{{ tile.emoji }} {{ tile.label }}</dt>
            <dd class="text-2xl font-extrabold tracking-tight tabular-nums sm:text-3xl">{{ tile.value }}</dd>
            <p v-if="tile.hint" class="text-xs text-muted">{{ tile.hint }}</p>
          </div>
        </dl>
      </div>

      <!-- So'nggi ro'yxatdan o'tganlar -->
      <div class="space-y-3">
        <h2 class="text-lg font-bold">{{ t('admin.st.recentTitle') }}</h2>
        <div class="card overflow-x-auto">
          <table class="w-full min-w-[44rem] text-left text-sm">
            <thead class="bg-surface-2/70 text-xs text-muted">
              <tr>
                <th class="px-4 py-3 font-semibold">{{ t('admin.st.colName') }}</th>
                <th class="px-4 py-3 font-semibold">Email</th>
                <th class="px-4 py-3 font-semibold">{{ t('admin.st.colJoined') }}</th>
                <th class="px-4 py-3 font-semibold">{{ t('admin.st.colLastSeen') }}</th>
                <th class="px-3 py-3 text-right font-semibold" :title="t('admin.st.feature.habits')">🌱</th>
                <th class="px-3 py-3 text-right font-semibold" :title="t('admin.st.feature.tasks')">📝</th>
                <th class="px-4 py-3 text-right font-semibold" :title="t('admin.st.feature.notes')">🗒️</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="u in s.recent_users" :key="u.id" class="border-t border-line">
                <td class="px-4 py-2.5 font-semibold">
                  {{ u.name }}
                  <span v-if="u.is_admin" class="ml-1.5 rounded-full bg-accent-soft px-2 py-0.5 text-[11px] font-bold text-accent-ink">Admin</span>
                  <span v-if="!u.is_active" class="ml-1.5 rounded-full bg-danger-soft px-2 py-0.5 text-[11px] font-bold text-danger">
                    {{ t('admin.blockedBadge') }}
                  </span>
                </td>
                <td class="whitespace-nowrap px-4 py-2.5 text-muted">{{ u.email }}</td>
                <td class="whitespace-nowrap px-4 py-2.5 tabular-nums">{{ day(u.created_at) }}</td>
                <td class="whitespace-nowrap px-4 py-2.5 tabular-nums text-muted">
                  {{ u.last_seen_at ? formatUpdated(u.last_seen_at) : '—' }}
                </td>
                <td class="px-3 py-2.5 text-right tabular-nums">{{ fmt(u.habits) }}</td>
                <td class="px-3 py-2.5 text-right tabular-nums">{{ fmt(u.tasks) }}</td>
                <td class="px-4 py-2.5 text-right tabular-nums">{{ fmt(u.notes) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <p class="text-xs text-muted">{{ t('admin.st.note') }}</p>
    </template>
  </section>
</template>
