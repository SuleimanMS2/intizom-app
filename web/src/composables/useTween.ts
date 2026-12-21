import { onBeforeUnmount, ref, watch, type Ref } from 'vue'

const reduced = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Raqam o'zgarganda eski qiymatdan yangisiga silliq "sanab" o'tadi */
export function useTween(source: Ref<number>, duration = 700): Ref<number> {
  const value = ref(reduced ? source.value : 0)
  let raf = 0

  watch(
    source,
    (to) => {
      cancelAnimationFrame(raf)
      if (reduced) {
        value.value = to
        return
      }
      const from = value.value
      const t0 = performance.now()
      const step = (now: number) => {
        const k = Math.min(1, (now - t0) / duration)
        const eased = 1 - Math.pow(1 - k, 3)
        value.value = from + (to - from) * eased
        if (k < 1) raf = requestAnimationFrame(step)
      }
      raf = requestAnimationFrame(step)
    },
    { immediate: true },
  )

  onBeforeUnmount(() => cancelAnimationFrame(raf))
  return value
}
