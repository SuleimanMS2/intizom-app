<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { tips } from '@/lib/habits'

const DURATION = 5000 // har bir fikr 5 soniya
const COUNT = 4 // bir kunda almashadigan fikrlar soni

const { t, locale } = useI18n()

// Har kuni boshqa 4 ta fikr
const items = computed(() => {
  void locale.value
  const all = tips()
  const start = Math.floor(Date.now() / 86_400_000) % all.length
  return Array.from({ length: COUNT }, (_, i) => all[(start + i) % all.length])
})

const index = ref(0)
const cycle = ref(0) // halqa animatsiyasini qayta boshlash uchun kalit
const hovered = ref(false)

const reduced = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

function go(step: number) {
  index.value = (index.value + step + COUNT) % COUNT
  cycle.value++
}

watch(locale, () => {
  index.value = 0
  cycle.value++
})

const running = computed(() => !hovered.value && !reduced)
</script>

<template>
  <div
    class="rounded-2xl bg-accent-soft p-4"
    @mouseenter="hovered = true"
    @mouseleave="hovered = false"
    @focusin="hovered = true"
    @focusout="hovered = false"
  >
    <div class="flex items-center gap-2">
      <p class="flex-1 text-xs font-bold uppercase tracking-wider text-accent-ink">{{ t('tips.title') }}</p>

      <!-- 5 soniyalik taymer halqasi -->
      <svg viewBox="0 0 28 28" class="size-4 shrink-0 -rotate-90 text-accent-ink" aria-hidden="true">
        <circle cx="14" cy="14" r="11" fill="none" stroke="currentColor" stroke-opacity="0.2" stroke-width="3.5" />
        <circle
          :key="cycle"
          cx="14"
          cy="14"
          r="11"
          fill="none"
          stroke="currentColor"
          stroke-width="3.5"
          stroke-linecap="round"
          pathLength="100"
          stroke-dasharray="100"
          class="tip-ring"
          :style="{ animationDuration: `${DURATION}ms`, animationPlayState: running ? 'running' : 'paused' }"
          @animationend="go(1)"
        />
      </svg>
    </div>

    <div class="relative mt-1.5 min-h-[2.75rem] lg:min-h-[4.5rem]">
      <Transition name="tip" mode="out-in">
        <p :key="`${locale}-${index}`" class="text-sm font-medium leading-relaxed" aria-live="polite">
          {{ items[index] }}
        </p>
      </Transition>
    </div>

    <div class="mt-2 flex items-center justify-between">
      <div class="flex gap-1.5">
        <button
          v-for="(_, i) in items"
          :key="i"
          class="h-1.5 rounded-full transition-all"
          :class="i === index ? 'w-4 bg-accent-ink' : 'w-1.5 bg-accent-ink/30 hover:bg-accent-ink/60'"
          :aria-label="`${i + 1} / ${COUNT}`"
          :aria-current="i === index"
          @click="index = i; cycle++"
        />
      </div>
      <div class="flex gap-0.5">
        <button class="grid size-7 place-items-center rounded-lg text-accent-ink transition hover:bg-white/40" :aria-label="t('tips.prev')" @click="go(-1)">
          <ChevronLeft class="size-4" />
        </button>
        <button class="grid size-7 place-items-center rounded-lg text-accent-ink transition hover:bg-white/40" :aria-label="t('tips.next')" @click="go(1)">
          <ChevronRight class="size-4" />
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tip-ring {
  stroke-dashoffset: 100;
  animation-name: tip-fill;
  animation-timing-function: linear;
  animation-fill-mode: forwards;
}
@keyframes tip-fill {
  from {
    stroke-dashoffset: 100;
  }
  to {
    stroke-dashoffset: 0;
  }
}
.tip-enter-active,
.tip-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}
.tip-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.tip-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
