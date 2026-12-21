<script setup lang="ts">
import { Check } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Prayer, PrayerDay } from '@/api/types'
import {
  currentPrayer,
  entryLabel,
  formatDuration,
  nextPrayer,
  nowMin,
  planTimes,
  PRAYERS,
  prayerLabel,
  toMin,
} from '@/lib/prayer'

const props = defineProps<{ day: PrayerDay; isToday: boolean; isFuture: boolean }>()
const emit = defineEmits<{ toggle: [prayer: Prayer] }>()
const { t } = useI18n()

const now = ref(nowMin())
let timer = 0
onMounted(() => {
  timer = window.setInterval(() => (now.value = nowMin()), 30_000)
})
onBeforeUnmount(() => window.clearInterval(timer))

// Yoy geometriyasi: bomdoddan 40 daqiqa oldin — xuftondan 40 daqiqa keyin
const CX = 160
const CY = 168
const R = 138
const start = computed(() => toMin(props.day.times.fajr) - 40)
const end = computed(() => toMin(props.day.times.isha) + 40)
const frac = (m: number) => Math.min(1, Math.max(0, (m - start.value) / (end.value - start.value)))
const point = (f: number) => ({
  x: CX - R * Math.cos(Math.PI * f),
  y: CY - R * Math.sin(Math.PI * f),
})

const doneSet = computed(() => new Set(props.day.done))
const doneCount = computed(() => props.day.done.length)

const dots = computed(() =>
  PRAYERS.map((p) => {
    const t = toMin(props.day.times[p.key])
    const passed = !props.isFuture && (!props.isToday || t <= now.value)
    const jamoat = props.day.jamoat?.[p.key] ?? null
    return { ...p, ...point(frac(t)), time: props.day.times[p.key], jamoat, passed, done: doneSet.value.has(p.key) }
  }),
)

const nowFrac = computed(() => frac(now.value))
const sun = computed(() => point(nowFrac.value))
const isDaylight = computed(
  () => now.value >= toMin(props.day.times.sunrise) && now.value < toMin(props.day.times.maghrib),
)
// Jamoat jadvali bo'lsa, sanoq masjiddagi jamoat vaqtigacha
const plan = computed(() => planTimes(props.day))
const next = computed(() => nextPrayer(plan.value, now.value))
const current = computed(() => currentPrayer(props.day.times, now.value))

const ARC = `M ${CX - R} ${CY} A ${R} ${R} 0 0 1 ${CX + R} ${CY}`

function canToggle(d: { passed: boolean }) {
  return d.passed
}
</script>

<template>
  <section class="card overflow-hidden">
    <div class="flex items-center justify-between gap-3 px-5 pt-4">
      <div class="min-w-0">
        <p class="truncate text-sm font-bold">
          {{ t('prayer.title') }}
          <span v-if="day.is_friday" class="ml-1 rounded-full bg-accent-soft px-2 py-0.5 text-xs font-bold text-accent-ink">{{ t('prayer.jumuah') }}</span>
        </p>
        <p class="truncate text-xs text-muted">
          {{ t(`regions.${day.region}`) }}<template v-if="day.jamoat"> · {{ t('prayer.jamoatSuffix') }}</template>
        </p>
      </div>
      <span
        class="shrink-0 rounded-full px-2.5 py-1 text-xs font-bold tabular-nums"
        :class="doneCount === 5 ? 'bg-primary text-on-primary' : 'bg-surface-2 text-muted'"
      >
        {{ doneCount }} / 5
      </span>
    </div>

    <!-- Quyosh yoyi -->
    <div class="relative mx-auto max-w-sm px-4">
      <svg viewBox="0 0 320 180" class="w-full" role="img" :aria-label="t('prayer.arcAria', { n: day.done.length })">
        <defs>
          <linearGradient id="sky" x1="0" x2="1" y1="0" y2="0">
            <stop offset="0%" stop-color="#9c8cc8" />
            <stop offset="25%" stop-color="#e39a72" />
            <stop offset="50%" stop-color="#e2b866" />
            <stop offset="75%" stop-color="#e39a72" />
            <stop offset="100%" stop-color="#9c8cc8" />
          </linearGradient>
          <radialGradient id="glow">
            <stop offset="0%" stop-color="#f2b56b" stop-opacity="0.55" />
            <stop offset="100%" stop-color="#f2b56b" stop-opacity="0" />
          </radialGradient>
        </defs>

        <line :x1="CX - R - 8" :x2="CX + R + 8" :y1="CY" :y2="CY" stroke="var(--line)" stroke-width="1.5" stroke-dasharray="3 5" />
        <path :d="ARC" fill="none" stroke="var(--line)" stroke-width="5" stroke-linecap="round" />
        <path
          v-if="isToday"
          :d="ARC"
          fill="none"
          stroke="url(#sky)"
          stroke-width="5"
          stroke-linecap="round"
          pathLength="100"
          :stroke-dasharray="`${nowFrac * 100} 100`"
          style="transition: stroke-dasharray 1s ease"
        />

        <g v-for="d in dots" :key="d.key">
          <circle
            :cx="d.x"
            :cy="d.y"
            r="7"
            :fill="d.done ? 'var(--primary)' : 'var(--surface)'"
            :stroke="d.done ? 'var(--primary)' : d.passed ? 'var(--muted)' : 'var(--line)'"
            stroke-width="2.5"
            style="transition: fill 0.3s"
          />
        </g>

        <g v-if="isToday" style="transition: transform 1s ease" :transform="`translate(${sun.x} ${sun.y})`">
          <template v-if="isDaylight">
            <circle r="24" fill="url(#glow)" />
            <circle r="10" fill="#f2b56b" stroke="#fff" stroke-width="2.5" />
          </template>
          <template v-else>
            <circle r="9" fill="#c9c3e6" stroke="var(--surface)" stroke-width="2.5" />
            <circle r="7" cx="4" cy="-3" fill="var(--surface)" />
          </template>
        </g>

        <text :x="CX" y="112" text-anchor="middle" class="fill-[color:var(--muted)] text-[11px] font-semibold">
          <template v-if="isToday">
            {{ t(day.jamoat ? 'prayer.untilJamoat' : 'prayer.untilPrayer', { name: prayerLabel(next.key, day.is_friday) }) }}
          </template>
          <template v-else-if="isFuture">{{ t('prayer.futureDay') }}</template>
          <template v-else>{{ t('prayer.pastDay') }}</template>
        </text>
        <text :x="CX" y="138" text-anchor="middle" class="fill-[color:var(--ink)] text-[21px] font-extrabold">
          <template v-if="isToday">{{ formatDuration(next.inMin) }}</template>
          <template v-else>{{ t('prayer.doneOf5', { n: doneCount }) }}</template>
        </text>
        <text v-if="isToday && current" :x="CX" y="158" text-anchor="middle" class="fill-[color:var(--primary-strong)] text-[11px] font-semibold">
          {{ t('prayer.now', { name: prayerLabel(current, day.is_friday) }) }}
        </text>
      </svg>
    </div>

    <!-- 5 vaqt -->
    <div class="grid grid-cols-5 gap-1.5 px-3 pb-4 sm:gap-2 sm:px-5">
      <button
        v-for="d in dots"
        :key="d.key"
        class="group flex flex-col items-center gap-1 rounded-2xl px-1 py-2.5 transition disabled:cursor-not-allowed"
        :class="[
          d.done ? 'bg-primary-soft' : 'hover:bg-surface-2',
          isToday && next.key === d.key && toMin(plan[d.key]) > now ? 'ring-2 ring-accent/60' : '',
        ]"
        :disabled="!canToggle(d)"
        :aria-pressed="d.done"
        :aria-label="t(d.done ? 'prayer.markUndone' : 'prayer.markDone', { name: prayerLabel(d.key, day.is_friday), time: d.jamoat ?? d.time })"
        :title="!d.passed ? t('prayer.notYet') : undefined"
        @click="emit('toggle', d.key)"
      >
        <span class="text-[11px] font-semibold sm:text-xs" :class="d.done ? 'text-primary-strong' : 'text-muted'">
          {{ prayerLabel(d.key, day.is_friday) }}
        </span>
        <span class="text-sm font-extrabold tabular-nums sm:text-base" :title="d.jamoat ? t('prayer.jamoatTitle') : t('prayer.entryTitle')">
          {{ d.jamoat ?? d.time }}
        </span>
        <span v-if="d.jamoat" class="-mt-1 text-[10px] font-medium tabular-nums text-muted" :title="t('prayer.entryTitle')">
          {{ entryLabel(d.key) }} {{ d.time }}
        </span>
        <span
          class="grid size-6 place-items-center rounded-full border-2 transition"
          :class="d.done ? 'border-primary bg-primary text-on-primary' : d.passed ? 'border-muted/50 group-hover:border-primary' : 'border-line opacity-50'"
        >
          <Check v-if="d.done" class="animate-pop size-3.5" :stroke-width="3.5" />
        </span>
      </button>
    </div>
  </section>
</template>
