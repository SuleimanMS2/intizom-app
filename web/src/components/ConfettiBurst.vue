<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { HABIT_COLORS } from '@/lib/habits'

const canvas = ref<HTMLCanvasElement | null>(null)
const COLORS = Object.values(HABIT_COLORS)
let raf = 0

interface Piece {
  x: number
  y: number
  vx: number
  vy: number
  w: number
  c: string
  rot: number
  vr: number
}

function fire() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const el = canvas.value
  const ctx = el?.getContext('2d')
  if (!el || !ctx) return
  const W = window.innerWidth
  const H = window.innerHeight
  const dpr = window.devicePixelRatio || 1
  el.width = W * dpr
  el.height = H * dpr
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  const pieces: Piece[] = Array.from({ length: 110 }, () => ({
    x: W / 2 + (Math.random() - 0.5) * 80,
    y: H * 0.32,
    vx: (Math.random() - 0.5) * 13,
    vy: -Math.random() * 11 - 4,
    w: 5 + Math.random() * 5,
    c: COLORS[Math.floor(Math.random() * COLORS.length)],
    rot: Math.random() * Math.PI,
    vr: (Math.random() - 0.5) * 0.3,
  }))
  let frame = 0
  cancelAnimationFrame(raf)

  const step = () => {
    frame++
    ctx.clearRect(0, 0, W, H)
    const alpha = Math.max(0, 1 - frame / 150)
    for (const p of pieces) {
      p.vy += 0.32
      p.vx *= 0.985
      p.x += p.vx
      p.y += p.vy
      p.rot += p.vr
      ctx.save()
      ctx.globalAlpha = alpha
      ctx.translate(p.x, p.y)
      ctx.rotate(p.rot)
      ctx.fillStyle = p.c
      ctx.fillRect(-p.w / 2, -p.w / 3, p.w, p.w * 0.66)
      ctx.restore()
    }
    if (alpha > 0) raf = requestAnimationFrame(step)
    else ctx.clearRect(0, 0, W, H)
  }
  raf = requestAnimationFrame(step)
}

onBeforeUnmount(() => cancelAnimationFrame(raf))
defineExpose({ fire })
</script>

<template>
  <canvas ref="canvas" class="pointer-events-none fixed inset-0 z-[60] h-full w-full" aria-hidden="true" />
</template>
