<script setup lang="ts">
/**
 * Bosib turib tasdiqlanadigan tugma: halqa to'lguncha (duration ms) ushlab turilsa
 * `confirm` chiqadi. Erta qo'yib yuborilsa, barmoq siljisa (scroll) yoki ko'rsatkich
 * chiqib ketsa — bekor bo'ladi. Qisqa bosish `tap` beradi (maslahat ko'rsatish uchun).
 * Klaviatura: Space/Enter'ni bosib turish.
 */
import { onBeforeUnmount, ref } from 'vue'

const props = withDefaults(
  defineProps<{ duration?: number; disabled?: boolean; size?: number; label: string; tone?: 'primary' | 'quiet' }>(),
  { duration: 700, disabled: false, size: 64, tone: 'primary' },
)
const emit = defineEmits<{ confirm: []; tap: [] }>()

const holding = ref(false)
const fired = ref(false)
let timer = 0
let startedAt = 0
let origin: { x: number; y: number } | null = null

const R = 46
const C = 2 * Math.PI * R

function start(x?: number, y?: number) {
  if (props.disabled || holding.value) return
  holding.value = true
  fired.value = false
  startedAt = performance.now()
  origin = x == null || y == null ? null : { x, y }
  timer = window.setTimeout(() => {
    holding.value = false
    fired.value = true
    navigator.vibrate?.(18)
    emit('confirm')
    window.setTimeout(() => (fired.value = false), 650)
  }, props.duration)
}

function cancel() {
  if (!holding.value) return
  window.clearTimeout(timer)
  holding.value = false
  if (performance.now() - startedAt < 250) emit('tap')
}

function onDown(e: PointerEvent) {
  if (e.button !== 0) return
  try {
    ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
  } catch {
    /* ba'zi brauzerlarda capture bo'lmasligi mumkin — tugma baribir ishlaydi */
  }
  start(e.clientX, e.clientY)
}

function onMove(e: PointerEvent) {
  if (!holding.value || !origin) return
  if (Math.hypot(e.clientX - origin.x, e.clientY - origin.y) > 12) {
    window.clearTimeout(timer)
    holding.value = false
  }
}

function onKey(e: KeyboardEvent, down: boolean) {
  if (e.key !== ' ' && e.key !== 'Enter') return
  e.preventDefault()
  if (down && !e.repeat) start()
  if (!down) cancel()
}

onBeforeUnmount(() => window.clearTimeout(timer))
</script>

<template>
  <button
    type="button"
    class="hold"
    :class="[`tone-${tone}`, { holding, fired }]"
    :style="{ width: `${size}px`, height: `${size}px`, '--hold-ms': `${duration}ms` }"
    :disabled="disabled"
    :aria-label="label"
    @pointerdown="onDown"
    @pointermove="onMove"
    @pointerup="cancel"
    @pointercancel="cancel"
    @lostpointercapture="cancel"
    @keydown="onKey($event, true)"
    @keyup="onKey($event, false)"
    @contextmenu.prevent
    @click.prevent
  >
    <svg class="hold-ring" viewBox="0 0 100 100" aria-hidden="true">
      <circle class="track" cx="50" cy="50" :r="R" />
      <circle class="fill" cx="50" cy="50" :r="R" :stroke-dasharray="C" :stroke-dashoffset="holding || fired ? 0 : C" />
    </svg>
    <span class="face"><slot /></span>
  </button>
</template>

<style scoped>
.hold {
  position: relative;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  border-radius: 9999px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
  touch-action: manipulation;
  transition: transform 0.2s ease;
}
.hold:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.hold-ring {
  position: absolute;
  inset: 0;
  transform: rotate(-90deg);
}
.track,
.fill {
  fill: none;
  stroke-width: 5;
}
.track {
  stroke: color-mix(in oklab, var(--muted) 28%, transparent);
}
.fill {
  stroke-linecap: round;
  /* Qo'yib yuborilganda tez orqaga qaytadi */
  transition: stroke-dashoffset 0.22s ease-out;
}
.holding .fill {
  transition: stroke-dashoffset var(--hold-ms) linear;
}
.face {
  position: absolute;
  inset: 7px;
  display: grid;
  place-items: center;
  border-radius: 9999px;
  transition: transform 0.25s cubic-bezier(0.2, 0.8, 0.2, 1), background-color 0.2s;
}
.holding .face {
  transform: scale(0.92);
  transition-duration: var(--hold-ms);
}
.fired .face {
  animation: pop 0.5s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.tone-primary .fill {
  stroke: var(--primary);
}
.tone-primary .face {
  background: var(--primary);
  color: var(--on-primary);
}
.tone-quiet .fill {
  stroke: var(--accent);
}
.tone-quiet .face {
  background: var(--surface-2);
  color: var(--ink);
}

@keyframes pop {
  40% {
    transform: scale(1.08);
  }
}
@media (prefers-reduced-motion: reduce) {
  .holding .face,
  .fired .face {
    transform: none;
    animation: none;
  }
}
</style>
