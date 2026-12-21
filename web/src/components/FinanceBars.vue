<script setup lang="ts">
/**
 * Kunlar kesimida xarajat (marjon) yoki daromad (yashil) ustunlari.
 * Ustunlar pastdan o'sib chiqadi, ustiga kelinganda shu kun summalari ko'rinadi.
 */
import { computed, onMounted, ref } from 'vue'
import type { FinanceDay, FinanceKind } from '@/api/types'
import { formatDay, fromISO, todayISO, weekdaysShort } from '@/lib/date'
import { fmtMoney, fmtShort } from '@/lib/finance'

const props = defineProps<{
  days: FinanceDay[]
  kind: FinanceKind
  label: string
}>()

const grown = ref(false)
onMounted(() => requestAnimationFrame(() => (grown.value = true)))

const val = (d: FinanceDay) => (props.kind === 'income' ? d.income : d.expense)
const max = computed(() => Math.max(1, ...props.days.map(val)))
// Yuqori chiziq uchun "chiroyli" qiymat: 1, 2, 5 × 10ⁿ
const top = computed(() => {
  const m = max.value
  const p = Math.pow(10, Math.floor(Math.log10(m)))
  const n = m / p
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * p
})
const h = (v: number) => (grown.value ? `${(v / top.value) * 100}%` : '0%')

const many = computed(() => props.days.length > 10)
const today = todayISO()
const label = (iso: string, i: number) => {
  if (!many.value) return weekdaysShort()[(fromISO(iso).getDay() + 6) % 7]
  const day = fromISO(iso).getDate()
  // Oyda: 1, 5, 10, 15, ... kunlar
  return day === 1 || day % 5 === 0 || i === props.days.length - 1 ? String(day) : ''
}

const hover = ref<number | null>(null)
const tip = computed(() => (hover.value === null ? null : props.days[hover.value]))
</script>

<template>
  <div class="bars-wrap relative" @pointerleave="hover = null">
    <!-- Yo'riqnoma chiziqlari -->
    <div class="pointer-events-none absolute inset-x-0 top-0 bottom-6" aria-hidden="true">
      <div v-for="k in [1, 0.5, 0]" :key="k" class="grid-line" :style="{ bottom: `${k * 100}%` }">
        <span v-if="k > 0">{{ fmtShort(top * k) }}</span>
      </div>
    </div>

    <div class="relative flex h-52 items-end gap-[3px] pb-6 pl-14 sm:gap-1">
      <button
        v-for="(d, i) in days"
        :key="d.date"
        type="button"
        class="col group relative flex h-full flex-1 flex-col items-center justify-end"
        :class="{ 'is-hover': hover === i }"
        :aria-label="`${formatDay(d.date)}: ${label} ${fmtMoney(val(d))}`"
        @pointerenter="hover = i"
        @focus="hover = i"
        @blur="hover = null"
      >
        <span class="flex h-full w-full items-end justify-center">
          <span
            class="bar"
            :class="kind === 'income' ? 'in' : 'out'"
            :style="{
              height: h(val(d)),
              transitionDelay: `${i * (many ? 12 : 45)}ms`,
            }"
          />
        </span>
        <span
          class="absolute -bottom-6 text-[10px] font-bold tabular-nums"
          :class="d.date === today ? 'text-primary-strong' : 'text-muted'"
          >{{ label(d.date, i) }}</span
        >
      </button>
    </div>

    <!-- Kun ma'lumoti -->
    <Transition name="tip">
      <div v-if="tip && val(tip)" class="tip">
        <p class="font-bold">{{ formatDay(tip.date) }}</p>
        <p class="flex items-center gap-1.5"><span class="dot" :class="kind === 'income' ? 'in' : 'out'" />{{ fmtMoney(val(tip)) }}</p>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.grid-line {
  position: absolute;
  left: 3.5rem;
  right: 0;
  border-top: 1px dashed color-mix(in oklab, var(--line) 80%, transparent);
}
.grid-line span {
  position: absolute;
  left: -3.5rem;
  top: -0.5rem;
  width: 3.1rem;
  white-space: nowrap;
  text-align: right;
  font-size: 10px;
  font-weight: 700;
  color: var(--muted);
}
.col {
  border-radius: 0.4rem;
  transition: background-color 0.2s;
}
.col.is-hover {
  background: color-mix(in oklab, var(--ink) 5%, transparent);
}
.bar {
  width: min(70%, 22px);
  min-height: 0;
  border-radius: 4px 4px 2px 2px;
  transition: height 0.7s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.bar.in,
.dot.in {
  background: linear-gradient(180deg, color-mix(in oklab, var(--fin-in) 70%, white), var(--fin-in));
}
.bar.out,
.dot.out {
  background: linear-gradient(180deg, color-mix(in oklab, var(--fin-out) 70%, white), var(--fin-out));
}
.dot {
  width: 0.55rem;
  height: 0.55rem;
  border-radius: 9999px;
}
.tip {
  position: absolute;
  right: 0;
  top: -0.25rem;
  z-index: 2;
  border-radius: 0.9rem;
  border: 1px solid var(--line);
  background: var(--surface);
  padding: 0.5rem 0.75rem;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  box-shadow: var(--shadow-lg);
}
.tip-enter-active,
.tip-leave-active {
  transition:
    opacity 0.15s,
    transform 0.15s;
}
.tip-enter-from,
.tip-leave-to {
  opacity: 0;
  transform: translateY(4px);
}
@media (prefers-reduced-motion: reduce) {
  .bar {
    transition: none;
  }
}
</style>
