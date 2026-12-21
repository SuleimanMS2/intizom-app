import { nextTick, ref, type Ref } from 'vue'
import { flip, measure, measureFlip, morph, prefersReducedMotion } from '@/lib/morph'

/** classic — faqat Bugun sahifasida: eski bir ustunli ko'rinish */
export type ViewMode = 'classic' | 'cards' | 'list'

const MODES: ViewMode[] = ['classic', 'cards', 'list']

/**
 * Sahifa ko'rinishi: tanlov eslab qolinadi. Almashganda `stage` ichidagi [data-morph]
 * elementlar arvoh bloklar bilan yangi joyiga uchadi, `layout` ichidagi [data-flip]
 * bloklar esa yangi o'rniga surilib boradi.
 */
export function useViewMode(
  storageKey: string,
  opts: { initial?: ViewMode; allowed?: ViewMode[]; layout?: Ref<HTMLElement | null>; onChange?: (v: ViewMode) => void } = {},
) {
  const key = `intizom-view-${storageKey}`
  const allowed = opts.allowed ?? ['cards', 'list']
  const fallback = opts.initial ?? allowed[0]
  const view = ref<ViewMode>(read())
  const stage = ref<HTMLElement | null>(null)
  const morphing = ref(false)
  let busy = false

  function read(): ViewMode {
    try {
      const v = localStorage.getItem(key) as ViewMode | null
      return v && MODES.includes(v) && allowed.includes(v) ? v : fallback
    } catch {
      return fallback
    }
  }

  function apply(v: ViewMode) {
    view.value = v
    opts.onChange?.(v)
    try {
      localStorage.setItem(key, v)
    } catch {
      /* e'tiborsiz */
    }
  }

  async function setView(v: ViewMode) {
    if (v === view.value || busy) return
    if (prefersReducedMotion()) {
      apply(v)
      return
    }
    const from = measure(stage.value)
    const blocks = measureFlip(opts.layout?.value ?? null)
    busy = true
    morphing.value = from.size > 0
    apply(v)
    await nextTick()
    try {
      await Promise.all([
        from.size && stage.value
          ? morph({ from, to: measure(stage.value), stage: stage.value.getBoundingClientRect(), toList: v !== 'cards' })
          : Promise.resolve(),
        blocks.size ? flip(opts.layout?.value ?? null, blocks) : Promise.resolve(),
      ])
    } finally {
      morphing.value = false
      busy = false
    }
  }

  return { view, stage, morphing, setView }
}
