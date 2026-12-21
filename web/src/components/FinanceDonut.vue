<script setup lang="ts">
/**
 * Kategoriyalar bo'yicha halqa diagramma. Bo'laklar ochilganda chizilib chiqadi,
 * ustiga kelinganda (yoki tanlanganda) markazda o'sha kategoriya ko'rinadi.
 */
import { computed, onMounted, ref } from 'vue'
import { fmtMoney } from '@/lib/finance'
import { useTween } from '@/composables/useTween'

export interface DonutItem {
  id: number | null
  label: string
  icon: string
  color: string
  value: number
}

const props = defineProps<{
  items: DonutItem[]
  selected?: number | null | undefined
  centerLabel: string
  currency: string
}>()
// undefined — hech narsa tanlanmagan; null — "Kategoriyasiz"
const emit = defineEmits<{ select: [id: number | null | undefined] }>()

const R = 78
const C = 2 * Math.PI * R
const GAP = 3 // bo'laklar orasidagi bo'shliq (px, aylana bo'ylab)

const drawn = ref(false)
onMounted(() => requestAnimationFrame(() => (drawn.value = true)))

const hover = ref<number | null | undefined>(undefined)
const total = computed(() => props.items.reduce((s, i) => s + i.value, 0))

const segments = computed(() => {
  let acc = 0
  const many = props.items.length > 1
  return props.items.map((it) => {
    const frac = total.value ? it.value / total.value : 0
    const len = Math.max(0, frac * C - (many ? GAP : 0))
    const seg = { ...it, frac, len, offset: -acc }
    acc += frac * C
    return seg
  })
})

// Markaz: ustiga kelingan → tanlangan → jami
const focusId = computed(() => (hover.value !== undefined ? hover.value : props.selected))
const focused = computed(() => (focusId.value === undefined ? null : (segments.value.find((s) => s.id === focusId.value) ?? null)))
const centerValue = computed(() => (focused.value ? focused.value.value : total.value))
const shown = useTween(centerValue)
</script>

<template>
  <div class="donut relative mx-auto aspect-square w-full max-w-[15rem]">
    <svg viewBox="0 0 200 200" class="size-full -rotate-90" role="img" :aria-label="centerLabel">
      <circle cx="100" cy="100" :r="R" fill="none" stroke="var(--surface-2)" stroke-width="22" />
      <circle
        v-for="(s, i) in segments"
        :key="String(s.id)"
        class="seg"
        :class="{
          dim: focusId !== undefined && focusId !== s.id,
          on: focusId === s.id,
        }"
        cx="100"
        cy="100"
        :r="R"
        fill="none"
        :stroke="s.color"
        stroke-width="22"
        :stroke-dasharray="`${drawn ? s.len : 0} ${C}`"
        :stroke-dashoffset="s.offset"
        :style="{ transitionDelay: drawn ? `${i * 60}ms` : '0ms' }"
        @pointerenter="hover = s.id"
        @pointerleave="hover = undefined"
        @click="emit('select', selected === s.id ? undefined : s.id)"
      />
    </svg>
    <div class="pointer-events-none absolute inset-0 grid place-items-center text-center">
      <div class="max-w-[62%]">
        <Transition name="swap" mode="out-in">
          <p :key="focused ? String(focused.id) : 'all'" class="truncate text-xs font-bold text-muted">
            <template v-if="focused">{{ focused.icon }} {{ focused.label }}</template>
            <template v-else>{{ centerLabel }}</template>
          </p>
        </Transition>
        <p class="mt-1 text-xl font-extrabold leading-tight tabular-nums tracking-tight sm:text-2xl">
          {{ fmtMoney(shown) }}
        </p>
        <p class="text-[11px] font-semibold text-muted">
          {{ focused ? `${Math.round(focused.frac * 100)}%` : currency }}
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.seg {
  cursor: pointer;
  transition:
    stroke-dasharray 0.9s cubic-bezier(0.2, 0.7, 0.2, 1),
    stroke-dashoffset 0.9s cubic-bezier(0.2, 0.7, 0.2, 1),
    stroke-width 0.25s ease,
    opacity 0.25s ease;
}
.seg.on {
  stroke-width: 28;
}
.seg.dim {
  opacity: 0.35;
}
.swap-enter-active,
.swap-leave-active {
  transition:
    opacity 0.15s ease,
    transform 0.15s ease;
}
.swap-enter-from {
  opacity: 0;
  transform: translateY(4px);
}
.swap-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
@media (prefers-reduced-motion: reduce) {
  .seg {
    transition: none;
  }
}
</style>
