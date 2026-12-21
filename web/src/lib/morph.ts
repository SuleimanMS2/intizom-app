/**
 * Kartalar ↔ ro'yxat o'tish animatsiyasi (Odatlar, Bugun, Qoralama, Statistika).
 *
 * Animatsiyada qatnashadigan har bir element o'zini belgilaydi:
 *   data-morph="kalit"  data-morph-label="Nomi"  data-morph-icon="📚"  data-morph-color="#9b8ec4"
 * O'tishda har bir kalit uchun "arvoh" blok chiziladi va u uch nuqta orqali uchadi:
 *   eski joyi → tepada yonma-yon bir qator (nechta element bo'lsa, shuncha bo'lak) → yangi joyi.
 */

interface Ghost {
  key: string
  label: string
  icon: string
  color: string
  rect: DOMRect
}

interface Box {
  left: number
  top: number
  width: number
  height: number
  radius: number
}

const EASE = 'cubic-bezier(0.22, 0.9, 0.24, 1)'
const DURATION = 1700
const DURATION_DIRECT = 950
const STAGGER = 120
/** Bir vaqtda uchadigan bloklar soni chegarasi (ko'p bo'lsa, faqat ekrandagilari) */
const MAX_GHOSTS = 12

export function prefersReducedMotion(): boolean {
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
}

/** `[data-morph]` elementlarining ekrandagi o'rni va ko'rinishi */
export function measure(root: HTMLElement | null): Map<string, Ghost> {
  const out = new Map<string, Ghost>()
  root?.querySelectorAll<HTMLElement>('[data-morph]').forEach((el) => {
    const key = el.dataset.morph!
    if (out.has(key)) return
    out.set(key, {
      key,
      label: el.dataset.morphLabel ?? '',
      icon: el.dataset.morphIcon ?? '',
      color: el.dataset.morphColor || 'var(--primary)',
      rect: el.getBoundingClientRect(),
    })
  })
  return out
}

function box(r: DOMRect, radius: number): Box {
  return { left: r.left, top: r.top, width: r.width, height: r.height, radius }
}

function frame(b: Box, extra: Keyframe = {}): Keyframe {
  return {
    left: `${b.left}px`,
    top: `${b.top}px`,
    width: `${b.width}px`,
    height: `${b.height}px`,
    borderRadius: `${b.radius}px`,
    // Har bir bosqich o'zining yumshoq tezlanishi bilan (butun animatsiya chiziqli vaqtda)
    easing: EASE,
    ...extra,
  }
}

function ghostEl(g: Ghost): HTMLElement {
  const el = document.createElement('div')
  el.className = 'morph-ghost'
  el.style.setProperty('--c', g.color)
  if (g.icon) {
    const icon = document.createElement('span')
    icon.className = 'morph-ghost-icon'
    icon.textContent = g.icon
    el.append(icon)
  }
  const name = document.createElement('span')
  name.className = 'morph-ghost-name'
  name.textContent = g.label
  el.append(name)
  return el
}

const inView = (r: DOMRect) => r.bottom > 0 && r.top < window.innerHeight && r.width > 0

export async function morph(opts: {
  from: Map<string, Ghost>
  to: Map<string, Ghost>
  stage: DOMRect
  /** Kartalar → ro'yxat (burchaklar yumaloqdan to'g'riga) */
  toList: boolean
}): Promise<void> {
  const { from, to, stage, toList } = opts
  // Yangi tartib bo'yicha; faqat ekranda ko'rinib turganlari
  const list = [...to.values()]
    .filter((g) => from.has(g.key) && inView(from.get(g.key)!.rect))
    .slice(0, MAX_GHOSTS)
  if (!list.length) return

  const n = list.length
  const gap = 12
  const midW = (stage.width - gap * (n - 1)) / n
  const useMid = midW >= 72
  const midTop = Math.max(stage.top, 8) + 6
  const midH = 64
  const duration = useMid ? DURATION : DURATION_DIRECT

  const layer = document.createElement('div')
  layer.className = 'morph-layer'
  document.body.append(layer)

  const animations = list.map((target, i) => {
    const source = from.get(target.key)!
    const el = ghostEl({ ...target, label: target.label || source.label, icon: target.icon || source.icon })
    layer.append(el)
    const frames: Keyframe[] = [frame(box(source.rect, toList ? 20 : 4), { offset: 0 })]
    if (useMid) {
      const mid: Box = { left: stage.left + i * (midW + gap), top: midTop, width: midW, height: midH, radius: 16 }
      frames.push(frame(mid, { offset: 0.42 }), frame(mid, { offset: 0.52 }))
    }
    frames.push(frame(box(target.rect, toList ? 4 : 20), { offset: 1 }))
    return el.animate(frames, { duration, delay: i * STAGGER, easing: 'linear', fill: 'both' })
  })

  // Brauzer animatsiyani to'xtatib qo'ysa ham (yashirin vkladka) kontent yashirin qolib ketmasin
  await Promise.race([
    Promise.all(animations.map((a) => a.finished.catch(() => undefined))),
    new Promise((r) => window.setTimeout(r, duration + n * STAGGER + 400)),
  ])
  layer.classList.add('is-leaving')
  window.setTimeout(() => layer.remove(), 320)
}

/** Joylashuv o'zgaradigan katta bloklar (`data-flip`) — o'z joyidan yangi joyiga suriladi */
export function measureFlip(root: HTMLElement | null): Map<string, DOMRect> {
  const out = new Map<string, DOMRect>()
  root?.querySelectorAll<HTMLElement>('[data-flip]').forEach((el) => {
    out.set(el.dataset.flip!, el.getBoundingClientRect())
  })
  return out
}

export async function flip(root: HTMLElement | null, before: Map<string, DOMRect>): Promise<void> {
  if (!root) return
  const anims: Animation[] = []
  let i = 0
  root.querySelectorAll<HTMLElement>('[data-flip]').forEach((el) => {
    const prev = before.get(el.dataset.flip!)
    if (!prev) return
    const now = el.getBoundingClientRect()
    const dx = prev.left - now.left
    const dy = prev.top - now.top
    if (Math.abs(dx) < 1 && Math.abs(dy) < 1 && Math.abs(prev.width - now.width) < 1) return
    // Kenglik o'zgarsa — chetdan biroz "cho'zilib" kiradi
    const sx = now.width ? prev.width / now.width : 1
    anims.push(
      el.animate(
        [
          { transform: `translate(${dx}px, ${dy}px) scaleX(${sx})`, transformOrigin: 'top left', opacity: 0.85, easing: EASE },
          { transform: 'none', transformOrigin: 'top left', opacity: 1 },
        ],
        { duration: 1100, delay: i++ * 90, fill: 'both' },
      ),
    )
  })
  await Promise.race([
    Promise.all(anims.map((a) => a.finished.catch(() => undefined))),
    new Promise((r) => window.setTimeout(r, 1100 + i * 90 + 300)),
  ])
  anims.forEach((a) => a.cancel())
}
