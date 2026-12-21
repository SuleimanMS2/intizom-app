<script setup lang="ts">
/**
 * Ichidagi mazmun balandligi o'zgarsa (masalan, hafta → oy), blok balandligi
 * birdaniga sakramasdan silliq o'zgaradi.
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'

const inner = ref<HTMLElement | null>(null)
const height = ref<number | null>(null)
let observer: ResizeObserver | null = null

onMounted(() => {
  if (!inner.value) return
  observer = new ResizeObserver(([entry]) => {
    height.value = Math.ceil(entry.borderBoxSize?.[0]?.blockSize ?? entry.target.getBoundingClientRect().height)
  })
  observer.observe(inner.value)
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div class="smooth-height" :style="{ height: height === null ? undefined : `${height}px` }">
    <div ref="inner">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.smooth-height {
  overflow: hidden;
  transition: height 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
}
</style>
