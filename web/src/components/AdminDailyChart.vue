<script setup lang="ts">
/**
 * Admin statistikasi: kunlik faol foydalanuvchilar (ustunlar).
 * Ustunga kelinganda yoki ←/→ bilan shu kun tafsiloti ko'rinadi;
 * hech bir qiymat faqat sichqonchaga bog'liq bo'lmasin — pastda jadval ham bor.
 */
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { AdminDayPoint } from '@/api/types'
import { formatDay, formatLong } from '@/lib/date'

const props = defineProps<{ days: AdminDayPoint[]; fmt: (n: number) => string }>()
const { t } = useI18n()

const grown = ref(false)
onMounted(() => requestAnimationFrame(() => (grown.value = true)))

const max = computed(() => Math.max(1, ...props.days.map((d) => d.active)))
// Yuqori chiziq uchun "chiroyli" qiymat: 1, 2, 5 × 10ⁿ
const top = computed(() => {
  const p = Math.pow(10, Math.floor(Math.log10(max.value)))
  const n = max.value / p
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * p
})
const h = (v: number) => (grown.value && v ? `max(3px, ${(v / top.value) * 100}%)` : '0%')
const empty = computed(() => props.days.every((d) => d.active === 0 && d.signups === 0))
const ticks = computed(() => {
  const last = props.days.length - 1
  return [0, Math.floor(last / 2), last]
})

const active = ref<number | null>(null)
const point = computed(() => (active.value === null ? null : props.days[active.value]))
const tipLeft = computed(() => {
  if (active.value === null) return '0'
  const pos = (active.value + 0.5) / props.days.length
  // Ustun ustida, lekin karta chetidan chiqmasin
  return `clamp(5.5rem, calc(2.5rem + (100% - 2.5rem) * ${pos}), calc(100% - 5.5rem))`
})

function onKey(e: KeyboardEvent) {
  if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
  e.preventDefault()
  const cur = active.value ?? props.days.length - 1
  active.value = Math.min(props.days.length - 1, Math.max(0, cur + (e.key === 'ArrowRight' ? 1 : -1)))
}
</script>

<template>
  <div class="space-y-3">
    <p v-if="empty" class="grid h-48 place-items-center rounded-xl bg-surface-2/60 px-6 text-center text-sm text-muted">
      {{ t('admin.st.chartEmpty') }}
    </p>
    <div v-else class="relative" @pointerleave="active = null">
      <!-- Yo'riqnoma chiziqlari -->
      <div class="pointer-events-none absolute inset-x-0 top-2 bottom-0" aria-hidden="true">
        <div v-for="k in [1, 0.5]" :key="k" class="grid-line" :style="{ bottom: `${k * 100}%` }">
          <span>{{ fmt(top * k) }}</span>
        </div>
      </div>
      <div
        role="group"
        tabindex="0"
        :aria-label="`${t('admin.st.chartTitle')}. ${t('admin.st.tableView')} ↓`"
        class="relative ml-10 flex h-48 items-end gap-[2px] rounded-lg pt-2 outline-none focus-visible:ring-2 focus-visible:ring-primary"
        @keydown="onKey"
        @blur="active = null"
      >
        <div
          v-for="(d, i) in days"
          :key="d.day"
          class="flex h-full flex-1 items-end justify-center rounded-md transition-colors"
          :class="active === i ? 'bg-ink/5' : ''"
          aria-hidden="true"
          @pointerenter="active = i"
        >
          <span
            class="bar"
            :class="{ 'is-on': active === i }"
            :style="{ height: h(d.active), transitionDelay: `${i * (days.length > 31 ? 4 : 14)}ms` }"
          />
        </div>
      </div>
      <div class="ml-10 h-px bg-line" />
      <div class="ml-10 mt-1.5 flex justify-between text-[11px] font-semibold text-muted">
        <span v-for="i in ticks" :key="i">{{ formatDay(days[i].day) }}</span>
      </div>

      <Transition name="tip">
        <div v-if="point" role="status" class="tip" :style="{ left: tipLeft }">
          <p class="mb-1.5 font-semibold text-muted">{{ formatLong(point.day) }}</p>
          <p class="flex items-baseline gap-2">
            <span class="dot" /><span class="text-sm font-bold">{{ fmt(point.active) }}</span>
            <span class="text-muted">{{ t('admin.st.tipActive') }}</span>
          </p>
          <p class="flex items-baseline gap-2 pl-[1.1rem]">
            <span class="font-semibold">{{ fmt(point.actions) }}</span><span class="text-muted">{{ t('admin.st.tipActions') }}</span>
          </p>
          <p class="flex items-baseline gap-2 pl-[1.1rem]">
            <span class="font-semibold">{{ fmt(point.signups) }}</span><span class="text-muted">{{ t('admin.st.tipSignups') }}</span>
          </p>
        </div>
      </Transition>
    </div>

    <details class="text-sm">
      <summary class="cursor-pointer select-none text-xs font-semibold text-primary-strong hover:underline">
        {{ t('admin.st.tableView') }}
      </summary>
      <div class="mt-2 max-h-72 overflow-auto rounded-xl border border-line">
        <table class="w-full text-left text-xs">
          <thead class="sticky top-0 bg-surface-2 text-muted">
            <tr>
              <th class="px-3 py-2 font-semibold">{{ t('admin.st.day') }}</th>
              <th class="px-3 py-2 text-right font-semibold">{{ t('admin.st.colActive') }}</th>
              <th class="px-3 py-2 text-right font-semibold">{{ t('admin.st.colActions') }}</th>
              <th class="px-3 py-2 text-right font-semibold">{{ t('admin.st.colSignups') }}</th>
            </tr>
          </thead>
          <tbody class="tabular-nums">
            <tr v-for="d in [...days].reverse()" :key="d.day" class="border-t border-line">
              <td class="px-3 py-1.5">{{ formatDay(d.day) }}</td>
              <td class="px-3 py-1.5 text-right font-semibold">{{ fmt(d.active) }}</td>
              <td class="px-3 py-1.5 text-right">{{ fmt(d.actions) }}</td>
              <td class="px-3 py-1.5 text-right">{{ fmt(d.signups) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </div>
</template>

<style scoped>
.grid-line {
  position: absolute;
  left: 2.5rem;
  right: 0;
  border-top: 1px dashed color-mix(in oklab, var(--line) 80%, transparent);
}
.grid-line span {
  position: absolute;
  left: -2.5rem;
  top: -0.5rem;
  width: 2.1rem;
  text-align: right;
  font-size: 10px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--muted);
}
.bar {
  width: 100%;
  max-width: 22px;
  border-radius: 4px 4px 2px 2px;
  background: linear-gradient(180deg, color-mix(in oklab, var(--primary) 70%, white), var(--primary));
  transition: height 0.7s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.bar.is-on {
  background: var(--primary-strong);
}
.dot {
  width: 0.6rem;
  height: 0.6rem;
  flex-shrink: 0;
  align-self: center;
  border-radius: 9999px;
  background: var(--primary);
}
.tip {
  pointer-events: none;
  position: absolute;
  top: -0.25rem;
  z-index: 2;
  width: 11rem;
  transform: translateX(-50%);
  border-radius: 0.9rem;
  border: 1px solid var(--line);
  background: var(--surface);
  padding: 0.55rem 0.75rem;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  box-shadow: var(--shadow-lg);
}
.tip-enter-active,
.tip-leave-active {
  transition: opacity 0.15s;
}
.tip-enter-from,
.tip-leave-to {
  opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
  .bar {
    transition: none;
  }
}
</style>
