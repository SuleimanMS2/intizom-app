<script setup lang="ts">
import { ChevronDown, ChevronLeft, ChevronRight } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { DaySummary } from '@/api/types'
import SmoothHeight from './SmoothHeight.vue'
import { addDays, addMonths, fromISO, monthTitle, startOfMonth, startOfWeek, weekdaysShort } from '@/lib/date'

const props = defineProps<{ today: string; marks: Record<string, DaySummary> }>()
const selected = defineModel<string>({ required: true })
/** Ko'rinib turgan kunlar oralig'i (nuqtalarni yuklash uchun) */
const emit = defineEmits<{ range: [start: string, end: string] }>()
const { t, locale } = useI18n()

const EXPAND_KEY = 'intizom-calendar-expanded'
const expanded = ref(false) // standart — hafta ko'rinishi
try {
  expanded.value = localStorage.getItem(EXPAND_KEY) === '1'
} catch {
  /* e'tiborsiz */
}

const weekStart = ref(startOfWeek(selected.value))
const monthStart = ref(startOfMonth(selected.value))

watch(selected, (v) => {
  const w = startOfWeek(v)
  if (w !== weekStart.value) weekStart.value = w
  const m = startOfMonth(v)
  if (m !== monthStart.value) monthStart.value = m
})

// Oy to'ri: oyning birinchi haftasi dushanbasidan oxirgi haftasi yakshanbasigacha
const gridStart = computed(() => startOfWeek(monthStart.value))
const gridDays = computed(() => {
  const end = addDays(startOfWeek(addDays(addMonths(monthStart.value, 1), -1)), 6)
  const out: string[] = []
  for (let d = gridStart.value; d <= end; d = addDays(d, 1)) out.push(d)
  return out
})

const days = computed(() =>
  expanded.value ? gridDays.value : Array.from({ length: 7 }, (_, i) => addDays(weekStart.value, i)),
)

watch(
  days,
  (list) => emit('range', list[0], list[list.length - 1]),
  { immediate: true },
)

const title = computed(() => {
  void locale.value
  return monthTitle(expanded.value ? monthStart.value : addDays(weekStart.value, 3))
})
const labels = computed(() => {
  void locale.value
  return weekdaysShort()
})

function shift(step: number) {
  if (expanded.value) monthStart.value = addMonths(monthStart.value, step)
  else weekStart.value = addDays(weekStart.value, step * 7)
}

function toggleExpanded() {
  expanded.value = !expanded.value
  // Ochilganda tanlangan kunning oyi, yopilganda tanlangan kunning haftasi
  monthStart.value = startOfMonth(selected.value)
  weekStart.value = startOfWeek(selected.value)
  try {
    localStorage.setItem(EXPAND_KEY, expanded.value ? '1' : '0')
  } catch {
    /* e'tiborsiz */
  }
}

const inMonth = (iso: string) => iso.slice(0, 7) === monthStart.value.slice(0, 7)

function dotClass(iso: string) {
  const m = props.marks[iso]
  if (!m || !m.total) return ''
  if (iso === selected.value) return 'bg-on-primary/80'
  return m.done === m.total ? 'bg-primary' : 'bg-accent'
}
</script>

<template>
  <div class="card px-3 pb-1.5 pt-3 sm:px-4 sm:pt-4">
    <div class="mb-2 flex items-center justify-between px-1">
      <span class="text-sm font-semibold text-muted">{{ title }}</span>
      <div class="flex items-center gap-1">
        <button
          v-if="selected !== today"
          class="mr-1 rounded-lg px-2.5 py-1 text-xs font-semibold text-primary-strong hover:bg-primary-soft"
          @click="selected = today"
        >
          {{ t('week.backToToday') }}
        </button>
        <button class="icon-btn size-8!" :aria-label="expanded ? t('week.prevMonth') : t('week.prevWeek')" @click="shift(-1)">
          <ChevronLeft class="size-4" />
        </button>
        <button class="icon-btn size-8!" :aria-label="expanded ? t('week.nextMonth') : t('week.nextWeek')" @click="shift(1)">
          <ChevronRight class="size-4" />
        </button>
      </div>
    </div>

    <!-- Hafta ↔ oy: balandlik silliq o'zgaradi, kataklar yumshoq paydo bo'ladi -->
    <SmoothHeight>
    <Transition name="cal" mode="out-in">
    <div :key="expanded ? `m-${monthStart}` : `w-${weekStart}`">
    <!-- Oy ko'rinishida hafta kunlari sarlavhasi alohida qator -->
    <div v-if="expanded" class="grid grid-cols-7 gap-1 pb-1 sm:gap-2">
      <span v-for="l in labels" :key="l" class="text-center text-[11px] font-semibold uppercase tracking-wide text-muted">
        {{ l }}
      </span>
    </div>

    <div class="grid grid-cols-7 gap-1 sm:gap-2">
      <button
        v-for="(iso, i) in days"
        :key="iso"
        class="relative flex flex-col items-center rounded-2xl transition-colors"
        :class="[
          expanded ? 'gap-0.5 py-1.5' : 'gap-1 py-2',
          iso === selected ? 'bg-primary text-on-primary shadow-soft' : 'hover:bg-surface-2',
          expanded && !inMonth(iso) && iso !== selected ? 'opacity-35' : '',
        ]"
        :aria-pressed="iso === selected"
        :aria-label="iso"
        @click="selected = iso"
      >
        <span
          v-if="!expanded"
          class="text-[11px] font-semibold uppercase tracking-wide"
          :class="iso === selected ? 'opacity-90' : 'text-muted'"
        >
          {{ labels[i] }}
        </span>
        <span
          class="grid place-items-center rounded-full font-bold"
          :class="[
            expanded ? 'size-7 text-sm' : 'size-8 text-base',
            iso === today && iso !== selected ? 'text-primary-strong ring-2 ring-primary/40' : '',
          ]"
        >
          {{ fromISO(iso).getDate() }}
        </span>
        <span class="flex h-1.5 items-center">
          <span v-if="dotClass(iso)" class="size-1.5 rounded-full" :class="dotClass(iso)" />
        </span>
      </button>
    </div>
    </div>
    </Transition>
    </SmoothHeight>

    <div class="flex justify-center pt-1">
      <button
        class="flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold text-muted transition hover:bg-surface-2 hover:text-ink"
        :aria-expanded="expanded"
        @click="toggleExpanded"
      >
        {{ expanded ? t('week.collapse') : t('week.expand') }}
        <ChevronDown class="size-4 transition-transform duration-300" :class="expanded ? 'rotate-180' : ''" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.cal-enter-active,
.cal-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.cal-enter-from {
  opacity: 0;
  transform: translateY(-4px);
}
.cal-leave-to {
  opacity: 0;
}
</style>
