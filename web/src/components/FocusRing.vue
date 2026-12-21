<script setup lang="ts">
import { computed } from 'vue'

/** Pomodoro halqasi: to'q rangli disk, o'tgan vaqt yoyi va uchidagi nuqta */
const props = withDefaults(defineProps<{ progress: number; color: string; size?: number }>(), { size: 320 })

const R = 46
const C = 2 * Math.PI * R
const p = computed(() => Math.min(1, Math.max(0, props.progress)))
const dash = computed(() => `${C * p.value} ${C}`)
// Nuqta yoy uchida (12 dan soat yo'nalishida)
const knob = computed(() => {
  const a = p.value * 2 * Math.PI - Math.PI / 2
  return { x: 50 + R * Math.cos(a), y: 50 + R * Math.sin(a) }
})
</script>

<template>
  <!-- container-type: ichidagi matn o'lchami halqa kengligiga (cqw) bog'lanadi -->
  <div class="relative aspect-square [container-type:inline-size]" :style="{ width: `min(${size}px, 78vw)` }">
    <svg viewBox="0 0 100 100" class="absolute inset-0 size-full" aria-hidden="true">
      <circle cx="50" cy="50" r="50" :fill="color" class="transition-[fill] duration-500" />
      <circle cx="50" cy="50" :r="R" fill="none" stroke="white" stroke-opacity="0.14" stroke-width="3" />
      <circle
        cx="50"
        cy="50"
        :r="R"
        fill="none"
        stroke="white"
        stroke-opacity="0.85"
        stroke-width="3"
        stroke-linecap="round"
        :stroke-dasharray="dash"
        transform="rotate(-90 50 50)"
      />
      <circle :cx="knob.x" :cy="knob.y" r="2.6" fill="white" />
    </svg>
    <div class="absolute inset-0 grid place-items-center text-white">
      <div class="flex flex-col items-center text-center">
        <slot />
      </div>
    </div>
  </div>
</template>
