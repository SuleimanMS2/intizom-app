<script setup lang="ts">
import {
  ArrowRight,
  CalendarCheck,
  CalendarClock,
  ChartColumn,
  Check,
  ChevronDown,
  Flame,
  Globe,
  Languages,
  Moon,
  MoonStar,
  NotebookPen,
  Smartphone,
  Sparkles,
  Sprout,
  Star,
  Sun,
  SunMoon,
  Timer,
  Wallet,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, type Directive } from 'vue'
import { useI18n } from 'vue-i18n'
import AppLogo from '@/components/AppLogo.vue'
import BrandBackdrop from '@/components/BrandBackdrop.vue'
import FocusRing from '@/components/FocusRing.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import { colorOf, templates } from '@/lib/habits'
import { useAuth } from '@/stores/auth'
import { useUi } from '@/stores/ui'

const { t, locale } = useI18n()
const auth = useAuth()
const ui = useUi()
const year = new Date().getFullYear()

const L = (k: string, p?: Record<string, unknown>) => (p ? t(`landing.${k}`, p) : t(`landing.${k}`))

// Kirgan foydalanuvchiga "Ilovani ochish", mehmonga "Ro'yxatdan o'tish"
const primaryTo = computed(() => (auth.isAuthed ? '/' : '/register'))
const primaryLabel = computed(() => (auth.isAuthed ? L('nav.openApp') : L('nav.start')))

const reduced = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
const finePointer = typeof window !== 'undefined' && window.matchMedia('(pointer: fine)').matches

const NAV = ['features', 'plan', 'money', 'method', 'focus', 'faq'] as const

// ---------- Ilova namunasi (hero) ----------
const mockHabits = computed(() => {
  void locale.value
  const tp = templates()
  return [
    { ...tp[1], done: true, streak: 12 },
    { ...tp[0], done: true, streak: 8 },
    { ...tp[3], done: true, streak: 5 },
    { ...tp[4], done: false, streak: 3 },
  ]
})

// Odatlar lentasi (ikki qator, qarama-qarshi yo'nalishda)
const marquee = computed(() => {
  void locale.value
  const tp = templates()
  const half = Math.ceil(tp.length / 2)
  // Bitta guruh eng keng ekrandan ham uzun bo'lsin (≈3700px), aks holda chap tomonda bo'sh joy qoladi
  return [tp.slice(0, half), tp.slice(half).reverse()].map((row) => ({
    items: Array.from({ length: MARQUEE_REPEAT }, () => row).flat(),
    // Tezlik bir xil qolishi uchun davomiylik uzunlikka mos
    dur: `${row.length * MARQUEE_REPEAT * 5}s`,
  }))
})
const MARQUEE_REPEAT = 6

const FACTS = [
  { k: 'langs', to: 4, from: 0 },
  { k: 'two', to: 2, from: 0 },
  { k: 'pomo', to: 25, from: 0 },
  { k: 'ads', to: 0, from: 99 },
] as const

const WHO = [
  { icon: Sprout, color: 'sage', k: 'a' },
  { icon: MoonStar, color: 'lavender', k: 'b' },
  { icon: Timer, color: 'peach', k: 'c' },
] as const

// 3 ustunli "bento" to'r: 2 + 1 / 1 + 2 / 1 + 1 + 1 (planshetda 2 ustun)
const FEATURES = [
  { icon: ChartColumn, color: 'rose', k: 'stats', span: 'sm:col-span-2', side: true },
  { icon: CalendarCheck, color: 'sky', k: 'today' },
  { icon: Sprout, color: 'sage', k: 'habits' },
  { icon: Wallet, color: 'peach', k: 'finance', span: 'sm:col-span-2', side: true },
  { icon: MoonStar, color: 'lavender', k: 'prayer' },
  { icon: Timer, color: 'teal', k: 'focus' },
  { icon: NotebookPen, color: 'sand', k: 'notes', span: 'sm:col-span-2 lg:col-span-1' },
] as const

// Moliya kartasi: haftalik xarajat ustunchalari (namuna)
const MINI_BARS = [38, 62, 30, 84, 46, 100, 55]

// Moliya bo'limi namunasi: kategoriyalar bo'yicha xarajat
const MONEY_CATS = [
  { k: 'daily', icon: '🛒', color: 'sage', v: 1_626_000 },
  { k: 'car', icon: '🚗', color: 'sky', v: 1_238_000 },
  { k: 'home', icon: '🏠', color: 'sand', v: 1_027_000 },
  { k: 'other', icon: '📦', color: 'peach', v: 954_000 },
] as const
const MONEY_TOTAL = MONEY_CATS.reduce((sum, c) => sum + c.v, 0)
const DONUT_R = 42
const DONUT_C = 2 * Math.PI * DONUT_R
const moneySegs = (() => {
  let acc = 0
  return MONEY_CATS.map((c) => {
    const frac = c.v / MONEY_TOTAL
    const seg = { ...c, frac, len: Math.max(0, frac * DONUT_C - 2.5), off: -acc }
    acc += frac * DONUT_C
    return seg
  })
})()
// 1 500 000 — bo'shliq bilan guruhlash
const money = (n: number) => n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0')

const NOTES = [
  { c: 'sand', rot: -3, lines: [70, 45] },
  { c: 'sky', rot: 2, lines: [55, 80, 35] },
  { c: 'rose', rot: -1, lines: [60, 40] },
] as const

const METHOD = ['p1', 'p2', 'p3', 'p4'] as const

const PLATFORM = [
  { icon: Languages, k: 'langs' },
  { icon: SunMoon, k: 'theme' },
  { icon: Globe, k: 'sync' },
  { icon: Smartphone, k: 'android' },
] as const

const FAQ = ['1', '2', '3', '4', '5', '6'] as const

// Issiqlik xaritasi namunasi — barqaror "tasodifiy" naqsh
const heat = Array.from({ length: 70 }, (_, i) => {
  const r = Math.abs((Math.sin(i * 12.9898) * 43758.5453) % 1)
  return i > 60 ? 0.9 : r > 0.8 ? 0.95 : r > 0.45 ? 0.6 : r > 0.2 ? 0.3 : 0.08
})

// ---------- Kun rejasi: vazifalar o'zi belgilanib boradi ----------
const TASKS = [
  { k: 't1', time: '07:00', star: false },
  { k: 't2', time: '10:30', star: true },
  { k: 't3', time: '18:00', star: false },
  { k: 't4', time: '20:30', star: false },
] as const
const PLAN_STEPS = 7
const planStep = ref(reduced ? 4 : 0)
const taskState = (i: number) => {
  const s = planStep.value
  if (i === 3) return s >= 4 ? 'moved' : 'open'
  return s > i ? 'done' : 'open'
}
const planDone = computed(() => [0, 1, 2].filter((i) => taskState(i) === 'done').length)
let planTimer: number | undefined
const planEl = ref<HTMLElement | null>(null)

// ---------- Fokus: jonli taymer ----------
const FOCUS_TOTAL = 25 * 60
const focusLeft = ref(16 * 60 + 2)
const focusProgress = computed(() => 1 - focusLeft.value / FOCUS_TOTAL)
const focusText = computed(() => {
  const m = Math.floor(focusLeft.value / 60)
  const s = focusLeft.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})
let focusTimer: number | undefined

// ---------- Sahifa ichida silliq o'tish ----------
function go(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// ---------- Aylantirish: yuqoridagi chiziq va panel soyasi ----------
const scrolled = ref(false)
const progressEl = ref<HTMLElement | null>(null)
let raf = 0
function onScroll() {
  if (raf) return
  raf = requestAnimationFrame(() => {
    raf = 0
    const max = document.documentElement.scrollHeight - window.innerHeight
    const p = max > 0 ? window.scrollY / max : 0
    progressEl.value?.style.setProperty('--p', String(p))
    scrolled.value = window.scrollY > 8
  })
}

// ---------- Hero: kursorga ergashuvchi nur va telefonning 3D egilishi ----------
const heroEl = ref<HTMLElement | null>(null)
const tiltEl = ref<HTMLElement | null>(null)
function onHeroMove(e: PointerEvent) {
  if (!finePointer || reduced || !heroEl.value) return
  const r = heroEl.value.getBoundingClientRect()
  heroEl.value.style.setProperty('--hx', `${e.clientX - r.left}px`)
  heroEl.value.style.setProperty('--hy', `${e.clientY - r.top}px`)
  if (tiltEl.value) {
    const b = tiltEl.value.getBoundingClientRect()
    const x = (e.clientX - (b.left + b.width / 2)) / r.width
    const y = (e.clientY - (b.top + b.height / 2)) / r.height
    tiltEl.value.style.setProperty('--ry', `${(x * 14).toFixed(2)}deg`)
    tiltEl.value.style.setProperty('--rx', `${(-y * 10).toFixed(2)}deg`)
  }
}
function onHeroLeave() {
  tiltEl.value?.style.setProperty('--ry', '0deg')
  tiltEl.value?.style.setProperty('--rx', '0deg')
}

// ---------- Kartalarda kursor nuri ----------
const vSpot: Directive<HTMLElement> = {
  mounted(el) {
    el.classList.add('spot')
    if (!finePointer) return
    el.addEventListener('pointermove', (e) => {
      const r = el.getBoundingClientRect()
      el.style.setProperty('--mx', `${e.clientX - r.left}px`)
      el.style.setProperty('--my', `${e.clientY - r.top}px`)
    })
  },
}

// ---------- Paydo bo'lish va raqamlarni sanash ----------
let observer: IntersectionObserver | null = null
const onVisible = new WeakMap<Element, () => void>()
if (typeof IntersectionObserver !== 'undefined' && !reduced) {
  observer = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue
        e.target.classList.add('is-in')
        onVisible.get(e.target)?.()
        observer?.unobserve(e.target)
      }
    },
    { rootMargin: '0px 0px -8% 0px', threshold: 0.08 },
  )
}
const vReveal: Directive<HTMLElement> = {
  mounted(el) {
    el.classList.add('reveal')
    if (!observer) el.classList.add('is-in')
    else observer.observe(el)
  },
}
const vCount: Directive<HTMLElement, { to: number; from: number; group?: boolean }> = {
  mounted(el, { value }) {
    const show = (n: number) => (value.group ? money(n) : String(n))
    el.textContent = show(observer ? value.from : value.to)
    if (!observer) return
    onVisible.set(el, () => {
      const t0 = performance.now()
      const dur = 1400
      const step = (now: number) => {
        const k = Math.min(1, (now - t0) / dur)
        const eased = 1 - Math.pow(1 - k, 3)
        el.textContent = show(Math.round(value.from + (value.to - value.from) * eased))
        if (k < 1) requestAnimationFrame(step)
      }
      requestAnimationFrame(step)
    })
    observer.observe(el)
  },
}

// Reja kartasi ko'rinib turganda animatsiya aylanadi
let planObserver: IntersectionObserver | null = null

onMounted(() => {
  document.documentElement.classList.add('scroll-smooth')
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
  if (reduced) return
  focusTimer = window.setInterval(() => {
    focusLeft.value = focusLeft.value <= 0 ? FOCUS_TOTAL : focusLeft.value - 1
  }, 1000)
  if (planEl.value && typeof IntersectionObserver !== 'undefined') {
    planObserver = new IntersectionObserver(([e]) => {
      window.clearInterval(planTimer)
      if (e.isIntersecting) {
        planTimer = window.setInterval(() => (planStep.value = (planStep.value + 1) % PLAN_STEPS), 1300)
      }
    })
    planObserver.observe(planEl.value)
  }
})
onBeforeUnmount(() => {
  observer?.disconnect()
  planObserver?.disconnect()
  window.clearInterval(planTimer)
  window.clearInterval(focusTimer)
  window.removeEventListener('scroll', onScroll)
  cancelAnimationFrame(raf)
  document.documentElement.classList.remove('scroll-smooth')
})
</script>

<template>
  <div class="landing brand min-h-dvh overflow-x-clip bg-bg text-ink">
    <!-- Butun sahifa ortidagi sekin suzuvchi rangli nur -->
    <BrandBackdrop />

    <!-- ===== Yuqori panel ===== -->
    <header class="topbar sticky top-0 z-40" :class="{ 'is-scrolled': scrolled }">
      <div class="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4 sm:px-6">
        <RouterLink to="/welcome" class="brand shrink-0" aria-label="Intizom" @click.prevent="go('top')"><AppLogo animated /></RouterLink>

        <nav class="ml-6 hidden items-center gap-1 lg:flex" :aria-label="L('nav.menu')">
          <button v-for="s in NAV" :key="s" class="nav-link" @click="go(s)">
            {{ L(`nav.${s}`) }}
          </button>
        </nav>

        <div class="ml-auto flex items-center gap-1.5 sm:gap-2">
          <LanguageSwitch compact class="max-sm:hidden" />
          <!-- Tor telefonda joy "Kirish" tugmasiga beriladi (mavzu tugmasi pastki qismda ham bor) -->
          <button
            class="icon-btn theme-btn"
            :class="auth.isAuthed ? '' : 'max-[420px]:hidden'"
            :aria-label="ui.dark ? t('theme.toLight') : t('theme.toDark')"
            :title="ui.dark ? t('theme.toLight') : t('theme.toDark')"
            @click="ui.setDark(!ui.dark)"
          >
            <Transition name="spin" mode="out-in">
              <Sun v-if="ui.dark" key="sun" class="size-5" />
              <Moon v-else key="moon" class="size-5" />
            </Transition>
          </button>
          <RouterLink v-if="!auth.isAuthed" to="/login" class="btn btn-ghost px-2.5! sm:px-3!">{{ L('nav.login') }}</RouterLink>
          <RouterLink :to="primaryTo" class="btn btn-primary shine whitespace-nowrap px-3! sm:px-4!">{{ primaryLabel }}</RouterLink>
        </div>
      </div>
      <div ref="progressEl" class="scroll-bar" aria-hidden="true" />
    </header>

    <main class="relative z-[1]">
      <!-- ===== Hero ===== -->
      <section id="top" ref="heroEl" class="hero relative scroll-mt-16" @pointermove="onHeroMove" @pointerleave="onHeroLeave">
        <div class="hero-grid" aria-hidden="true" />
        <div class="hero-spot" aria-hidden="true" />
        <div class="relative mx-auto grid max-w-6xl items-center gap-14 px-4 pb-20 pt-12 sm:px-6 md:pt-20 lg:grid-cols-[1.05fr_1fr] lg:gap-8 lg:pb-28">
          <div v-reveal class="max-lg:text-center">
            <span class="badge">
              <span class="relative flex size-2">
                <span class="absolute inline-flex size-full animate-ping rounded-full bg-primary opacity-60" />
                <span class="relative inline-flex size-2 rounded-full bg-primary" />
              </span>
              {{ L('hero.badge') }}
            </span>
            <h1 class="mt-6 text-[clamp(2.4rem,6.2vw,4.4rem)] font-extrabold leading-[1.04] tracking-tight">
              {{ L('hero.title1') }}
              <span class="title-accent block">{{ L('hero.title2') }}</span>
            </h1>
            <p class="mx-auto mt-6 max-w-xl text-lg leading-relaxed text-muted lg:mx-0">{{ L('hero.lead') }}</p>
            <div class="mt-8 flex flex-wrap items-center gap-3 max-lg:justify-center">
              <RouterLink :to="primaryTo" class="btn btn-primary shine glow group px-6! py-3.5! text-base">
                {{ auth.isAuthed ? L('nav.openApp') : L('hero.cta') }}
                <ArrowRight class="size-5 transition-transform duration-300 group-hover:translate-x-1" />
              </RouterLink>
              <button class="btn btn-ghost ghost-pill px-5! py-3.5! text-base" @click="go('features')">{{ L('hero.cta2') }}</button>
            </div>
            <p v-if="!auth.isAuthed" class="mt-4 text-sm text-muted">{{ L('hero.note') }}</p>
          </div>

          <!-- Ilova ko'rinishi (HTML bilan chizilgan namuna) -->
          <div v-reveal class="relative mx-auto w-full max-w-[24rem]" style="--d: 120ms">
            <div class="phone-glow" aria-hidden="true" />
            <div ref="tiltEl" class="tilt">
              <div class="phone">
                <div class="flex items-start justify-between">
                  <div>
                    <p class="text-[11px] font-semibold text-muted">{{ L('mock.date') }}</p>
                    <p class="mt-0.5 text-lg font-extrabold tracking-tight">{{ L('mock.greet') }}</p>
                  </div>
                  <span class="avatar grid size-9 place-items-center rounded-full text-sm font-bold text-white">A</span>
                </div>

                <div class="mt-4 flex items-center gap-4 rounded-2xl border border-line bg-surface p-3.5">
                  <div class="relative size-14 shrink-0">
                    <svg viewBox="0 0 36 36" class="size-full -rotate-90">
                      <defs>
                        <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
                          <stop offset="0%" stop-color="var(--primary)" />
                          <stop offset="100%" stop-color="#5aa6a2" />
                        </linearGradient>
                      </defs>
                      <circle cx="18" cy="18" r="15" fill="none" stroke="var(--surface-2)" stroke-width="4" />
                      <circle class="ring-fill" cx="18" cy="18" r="15" fill="none" stroke="url(#ringGrad)" stroke-width="4" stroke-linecap="round" />
                    </svg>
                    <span class="absolute inset-0 grid place-items-center text-xs font-extrabold">60%</span>
                  </div>
                  <div class="min-w-0">
                    <p class="text-sm font-bold">{{ L('mock.progress') }}</p>
                    <p class="text-xs text-muted">{{ L('mock.progressText') }}</p>
                  </div>
                </div>

                <ul class="mt-3 space-y-2">
                  <li
                    v-for="(h, i) in mockHabits"
                    :key="h.name"
                    class="habit-row flex items-center gap-3 rounded-2xl border border-line bg-surface px-3 py-2.5"
                    :style="{ '--i': i }"
                  >
                    <span
                      class="check grid size-7 shrink-0 place-items-center rounded-full border-2"
                      :class="h.done ? 'is-done' : ''"
                      :style="h.done ? { background: colorOf(h.color), borderColor: colorOf(h.color), '--c': colorOf(h.color) } : { borderColor: 'var(--line)' }"
                    >
                      <Check v-if="h.done" class="size-4 text-white" stroke-width="3" />
                    </span>
                    <span class="text-base leading-none">{{ h.icon }}</span>
                    <span class="min-w-0 flex-1 truncate text-sm font-semibold" :class="h.done ? 'text-muted line-through decoration-line' : ''">{{ h.name }}</span>
                    <span class="flex items-center gap-0.5 text-xs font-bold text-accent-ink"><Flame class="flame size-3.5" />{{ h.streak }}</span>
                  </li>
                </ul>

                <div class="mt-3 flex items-center gap-2 rounded-2xl bg-primary-soft px-3 py-2.5 text-xs font-semibold text-primary-strong">
                  <CalendarClock class="size-4 shrink-0" /> {{ L('mock.nextTask') }}
                </div>
              </div>

              <!-- Suzuvchi kartalar -->
              <div class="float-card -bottom-8 -left-3 sm:-left-14" style="--f: 6s">
                <FocusRing :progress="focusProgress" color="#3d6b5a" :size="76">
                  <span class="text-[length:22cqw] font-extrabold tabular-nums">{{ focusText }}</span>
                </FocusRing>
                <div class="pr-1">
                  <p class="text-xs font-bold">{{ L('mock.focus') }}</p>
                  <p class="text-[11px] text-muted">Pomodoro</p>
                </div>
              </div>
              <div class="float-card -right-3 -top-6 sm:-right-10" style="--f: 7s; --delay: -2s">
                <span class="grid size-10 place-items-center rounded-xl bg-accent-soft text-accent-ink"><Flame class="flame size-5" /></span>
                <div class="pr-1">
                  <p class="text-sm font-extrabold">12</p>
                  <p class="text-[11px] text-muted">{{ L('mock.streak') }}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- ===== Raqamlar ===== -->
      <section class="mx-auto max-w-6xl px-4 sm:px-6">
        <div v-reveal class="facts card grid grid-cols-2 lg:grid-cols-4">
          <div v-for="f in FACTS" :key="f.k" class="fact">
            <p class="flex items-baseline gap-1.5">
              <span v-count="{ to: f.to, from: f.from }" class="fact-num tabular-nums" />
              <span class="font-bold text-ink">{{ L(`facts.${f.k}`) }}</span>
            </p>
            <p class="mt-1 text-sm text-muted">{{ L(`facts.${f.k}Text`) }}</p>
          </div>
        </div>
      </section>

      <!-- ===== Odatlar lentasi ===== -->
      <section class="py-14 md:py-20" :aria-label="L('marquee')">
        <p v-reveal class="mb-6 text-center text-sm font-bold text-muted"><Sparkles class="mr-1 inline size-4 text-accent" />{{ L('marquee') }}</p>
        <div class="marquee space-y-3">
          <div v-for="(row, r) in marquee" :key="r" class="marquee-row" :class="r === 1 ? 'reverse' : ''">
            <div class="marquee-track" :style="{ '--dur': row.dur }">
              <div v-for="g in 2" :key="g" class="marquee-group" :aria-hidden="g === 2">
                <span v-for="(h, i) in row.items" :key="i" class="chip" :style="{ '--c': colorOf(h.color) }">
                  <span class="text-base leading-none">{{ h.icon }}</span>{{ h.name }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- ===== Kimlar uchun ===== -->
      <section class="mx-auto max-w-6xl px-4 pb-16 sm:px-6 md:pb-24">
        <div v-reveal class="section-head">
          <p class="eyebrow">{{ L('who.eyebrow') }}</p>
          <h2 class="section-title">{{ L('who.title') }}</h2>
        </div>
        <div class="mt-10 grid gap-4 md:grid-cols-3">
          <article v-for="(w, i) in WHO" :key="w.k" v-reveal v-spot class="card lift p-6" :style="{ '--d': `${i * 80}ms`, '--c': colorOf(w.color) }">
            <span class="icon-tile"><component :is="w.icon" class="size-6" /></span>
            <h3 class="mt-5 text-lg font-bold">{{ L(`who.${w.k}`) }}</h3>
            <p class="mt-2 leading-relaxed text-muted">{{ L(`who.${w.k}Text`) }}</p>
          </article>
        </div>
      </section>

      <!-- ===== Imkoniyatlar ===== -->
      <section id="features" class="band scroll-mt-16">
        <div class="mx-auto max-w-6xl px-4 py-16 sm:px-6 md:py-24">
          <div v-reveal class="section-head">
            <p class="eyebrow">{{ L('features.eyebrow') }}</p>
            <h2 class="section-title">{{ L('features.title') }}</h2>
            <p class="section-lead">{{ L('features.lead') }}</p>
          </div>

          <div class="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <article
              v-for="(f, i) in FEATURES"
              :key="f.k"
              v-reveal
              v-spot
              class="card lift p-6"
              :class="'span' in f ? f.span : ''"
              :style="{ '--d': `${(i % 3) * 70}ms`, '--c': colorOf(f.color) }"
            >
              <div :class="'side' in f ? 'gap-6 sm:flex sm:items-center' : f.k === 'notes' ? 'gap-6 sm:flex sm:items-center lg:block' : ''">
                <div class="flex-1">
                  <span class="icon-tile"><component :is="f.icon" class="size-6" /></span>
                  <h3 class="mt-5 text-lg font-bold">{{ L(`features.${f.k}`) }}</h3>
                  <p class="mt-2 leading-relaxed text-muted">{{ L(`features.${f.k}Text`) }}</p>
                </div>
                <!-- Statistika: issiqlik xaritasi -->
                <div v-if="f.k === 'stats'" class="heat mt-6 grid shrink-0 grid-flow-col grid-rows-7 gap-1 sm:mt-0" aria-hidden="true">
                  <span
                    v-for="(v, j) in heat"
                    :key="j"
                    class="size-3 rounded-[4px] sm:size-3.5"
                    :style="{ background: `color-mix(in oklab, var(--primary) ${Math.round(v * 100)}%, var(--surface-2))`, '--i': j }"
                  />
                </div>
                <!-- Moliya: haftalik xarajat ustunchalari -->
                <div v-else-if="f.k === 'finance'" class="mini-bars mt-6 flex h-24 shrink-0 items-end gap-1.5 sm:mt-0" aria-hidden="true">
                  <span v-for="(b, j) in MINI_BARS" :key="j" class="mini-bar" :style="{ height: `${b}%`, '--i': j }" />
                </div>
                <!-- Qoralama: rangli qaydlar -->
                <div v-else-if="f.k === 'notes'" class="notes mt-6 flex shrink-0 justify-center gap-2.5 sm:mt-0 lg:mt-6" aria-hidden="true">
                  <span v-for="(n, j) in NOTES" :key="j" class="note" :style="{ '--c': colorOf(n.c), '--r': `${n.rot}deg`, '--i': j }">
                    <span v-for="(w, k) in n.lines" :key="k" class="note-line" :style="{ width: `${w}%` }" />
                  </span>
                </div>
              </div>
            </article>
          </div>
        </div>
      </section>

      <!-- ===== Kun rejasi ===== -->
      <section id="plan" class="mx-auto grid max-w-6xl scroll-mt-16 items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-2">
        <div v-reveal>
          <p class="eyebrow">{{ L('plan.eyebrow') }}</p>
          <h2 class="section-title text-left">{{ L('plan.title') }}</h2>
          <p class="mt-4 text-lg leading-relaxed text-muted">{{ L('plan.lead') }}</p>
          <ul class="mt-6 space-y-3">
            <li v-for="b in ['b1', 'b2', 'b3']" :key="b" class="flex items-start gap-3">
              <span class="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-primary-soft text-primary-strong"><Check class="size-4" stroke-width="3" /></span>
              <span class="font-semibold">{{ L(`plan.${b}`) }}</span>
            </li>
          </ul>
        </div>

        <div ref="planEl" v-reveal v-spot class="card plan-card mx-auto w-full max-w-md overflow-hidden p-0" style="--d: 100ms; --c: var(--primary)">
          <div class="flex items-center justify-between px-5 pb-3 pt-4">
            <div class="flex items-center gap-2 font-bold"><CalendarCheck class="size-5 text-primary" /> {{ L('plan.card') }}</div>
            <span class="rounded-full bg-surface-2 px-2.5 py-1 text-xs font-extrabold tabular-nums text-muted">{{ planDone }} / 3</span>
          </div>
          <div class="mx-5 h-1.5 overflow-hidden rounded-full bg-surface-2">
            <div class="plan-bar h-full rounded-full" :style="{ width: `${(planDone / 3) * 100}%` }" />
          </div>
          <ul class="mt-3 divide-y divide-line border-t border-line">
            <li v-for="(task, i) in TASKS" :key="task.k" class="task flex items-center gap-3.5 px-5 py-3.5" :class="`is-${taskState(i)}`">
              <span class="task-check grid size-6 shrink-0 place-items-center rounded-full border-2">
                <Check class="size-3.5" stroke-width="3.5" />
              </span>
              <span class="task-title min-w-0 flex-1 truncate font-semibold">{{ L(`plan.${task.k}`) }}</span>
              <Star v-if="task.star" class="size-4 shrink-0 fill-current text-accent" />
              <Transition name="chip">
                <span v-if="taskState(i) === 'moved'" class="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] font-bold text-accent-ink">{{ L('plan.tomorrow') }} →</span>
              </Transition>
              <span class="text-xs font-bold tabular-nums text-muted">{{ task.time }}</span>
            </li>
          </ul>
        </div>
      </section>

      <!-- ===== Moliya ===== -->
      <section id="money" class="relative scroll-mt-16">
        <div class="money-glow" aria-hidden="true" />
        <div class="relative mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-2">
          <div v-reveal class="lg:order-2">
            <p class="eyebrow">{{ L('money.eyebrow') }}</p>
            <h2 class="section-title text-left">{{ L('money.title') }}</h2>
            <p class="mt-4 text-lg leading-relaxed text-muted">{{ L('money.lead') }}</p>
            <ul class="mt-6 space-y-3">
              <li v-for="b in ['b1', 'b2', 'b3']" :key="b" class="flex items-start gap-3">
                <span class="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-accent-soft text-accent-ink"><Check class="size-4" stroke-width="3" /></span>
                <span class="font-semibold">{{ L(`money.${b}`) }}</span>
              </li>
            </ul>
          </div>

          <div v-reveal class="relative mx-auto w-full max-w-md lg:order-1" style="--d: 100ms">
            <div v-spot class="card money-card overflow-hidden p-0" style="--c: var(--accent)">
              <!-- Qoldiq -->
              <div class="money-hero">
                <div class="money-shine" aria-hidden="true" />
                <div class="relative flex items-center justify-between">
                  <p class="flex items-center gap-1.5 text-xs font-bold text-white/75"><Wallet class="size-4" /> {{ L('money.balance') }}</p>
                  <span class="rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-bold">{{ L('money.period') }}</span>
                </div>
                <p class="relative mt-2 text-[2.1rem] font-extrabold leading-none tracking-tight tabular-nums">
                  <span v-count="{ to: 5155000, from: 0, group: true }" />
                  <span class="text-sm font-bold text-white/70"> {{ L('money.currency') }}</span>
                </p>
                <div class="relative mt-4 grid grid-cols-2 gap-2 text-xs">
                  <p class="money-pill"><span class="dot in" />{{ L('money.income') }} <b class="ml-auto tabular-nums">+10&nbsp;000&nbsp;000</b></p>
                  <p class="money-pill"><span class="dot out" />{{ L('money.expense') }} <b class="ml-auto tabular-nums">−4&nbsp;845&nbsp;000</b></p>
                </div>
              </div>

              <!-- Qayerga ketdi -->
              <div class="p-5">
                <p class="text-sm font-extrabold">{{ L('money.spent') }}</p>
                <div class="mt-4 flex items-center gap-5">
                  <div class="relative size-28 shrink-0">
                    <svg viewBox="0 0 100 100" class="size-full -rotate-90" aria-hidden="true">
                      <circle cx="50" cy="50" :r="DONUT_R" fill="none" stroke="var(--surface-2)" stroke-width="11" />
                      <circle
                        v-for="(sg, j) in moneySegs"
                        :key="sg.k"
                        class="mseg"
                        cx="50"
                        cy="50"
                        :r="DONUT_R"
                        fill="none"
                        :stroke="colorOf(sg.color)"
                        stroke-width="11"
                        :stroke-dashoffset="sg.off"
                        :style="{ '--len': sg.len, '--c': DONUT_C, '--i': j }"
                      />
                    </svg>
                    <span class="absolute inset-0 grid place-items-center text-center">
                      <span class="leading-tight"><b class="block text-sm font-extrabold tabular-nums">−4,8</b><span class="text-[10px] font-bold text-muted">{{ t('finance.units.m') }}</span></span>
                    </span>
                  </div>
                  <ul class="min-w-0 flex-1 space-y-2.5">
                    <li v-for="(sg, j) in moneySegs" :key="sg.k" :style="{ '--c': colorOf(sg.color), '--i': j }">
                      <p class="flex items-center justify-between gap-2 text-xs font-bold">
                        <span class="truncate">{{ sg.icon }} {{ t(`finance.cat.${sg.k}`) }}</span>
                        <span class="tabular-nums text-muted">{{ Math.round(sg.frac * 100) }}%</span>
                      </p>
                      <span class="mtrack mt-1 block"><span class="mfill block" :style="{ width: `${sg.frac * 100}%` }" /></span>
                    </li>
                  </ul>
                </div>
              </div>
            </div>

            <!-- Hozirgina qo'shilgan xarajat -->
            <div class="float-card money-toast -bottom-6 -left-2 sm:-left-10" style="--f: 6.5s">
              <span class="grid size-9 place-items-center rounded-xl bg-accent-soft text-lg">☕</span>
              <p class="pr-1 text-xs font-bold">{{ L('money.added') }}</p>
            </div>
          </div>
        </div>
      </section>

      <!-- ===== Atom odatlar usuli ===== -->
      <section id="method" class="band scroll-mt-16">
        <div class="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-2">
          <div v-reveal>
            <p class="eyebrow">{{ L('method.eyebrow') }}</p>
            <h2 class="section-title text-left">{{ L('method.title') }}</h2>
            <p class="mt-4 text-lg leading-relaxed text-muted">{{ L('method.lead') }}</p>
            <figure class="quote mt-8">
              <blockquote class="text-xl font-bold leading-snug">“{{ t('profile.identityPrefix') }} {{ t('profile.identityPh') }}”</blockquote>
            </figure>
          </div>
          <ol class="grid gap-3 sm:grid-cols-2">
            <li v-for="(p, i) in METHOD" :key="p" v-reveal v-spot class="card lift step p-5" :style="{ '--d': `${i * 70}ms`, '--c': 'var(--primary)' }">
              <span class="step-ghost" aria-hidden="true">{{ i + 1 }}</span>
              <span class="step-num">{{ i + 1 }}</span>
              <h3 class="mt-4 font-bold">{{ L(`method.${p}`) }}</h3>
              <p class="mt-1.5 text-sm leading-relaxed text-muted">{{ L(`method.${p}Text`) }}</p>
            </li>
          </ol>
        </div>
      </section>

      <!-- ===== Fokus ===== -->
      <section id="focus" class="mx-auto grid max-w-6xl scroll-mt-16 items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-2">
        <div v-reveal>
          <p class="eyebrow">{{ L('focus.eyebrow') }}</p>
          <h2 class="section-title text-left">{{ L('focus.title') }}</h2>
          <p class="mt-4 text-lg leading-relaxed text-muted">{{ L('focus.lead') }}</p>
          <ul class="mt-6 space-y-3">
            <li v-for="b in ['b1', 'b2', 'b3']" :key="b" class="flex items-start gap-3">
              <span class="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-accent-soft text-accent-ink"><Check class="size-4" stroke-width="3" /></span>
              <span class="font-semibold">{{ L(`focus.${b}`) }}</span>
            </li>
          </ul>
        </div>
        <div v-reveal class="relative grid place-items-center py-6" style="--d: 100ms">
          <div class="focus-halo" aria-hidden="true" />
          <div class="orbit" aria-hidden="true"><span /><span /><span /></div>
          <FocusRing :progress="focusProgress" color="#3d6b5a" :size="300">
            <span class="text-[length:19cqw] font-extrabold leading-none tabular-nums tracking-tight">{{ focusText }}</span>
            <span class="mt-[3cqw] text-[length:max(0.875rem,5cqw)] font-medium text-white/80">Pomodoro</span>
          </FocusRing>
        </div>
      </section>

      <!-- ===== Platforma ===== -->
      <section class="mx-auto max-w-6xl px-4 pb-16 sm:px-6 md:pb-24">
        <h2 v-reveal class="section-title text-center">{{ L('platform.title') }}</h2>
        <div class="mt-10 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <div v-for="(p, i) in PLATFORM" :key="p.k" v-reveal v-spot class="card lift p-5" :style="{ '--d': `${i * 60}ms`, '--c': 'var(--primary)' }">
            <span class="icon-tile small"><component :is="p.icon" class="size-5" /></span>
            <p class="mt-4 font-bold">{{ L(`platform.${p.k}`) }}</p>
            <p class="mt-1 text-sm text-muted">{{ L(`platform.${p.k}Text`) }}</p>
          </div>
        </div>
      </section>

      <!-- ===== Savollar ===== -->
      <section id="faq" class="band scroll-mt-16">
        <div class="mx-auto max-w-3xl px-4 py-16 sm:px-6 md:py-24">
          <div v-reveal class="section-head">
            <p class="eyebrow">{{ L('faq.eyebrow') }}</p>
            <h2 class="section-title">{{ L('faq.title') }}</h2>
          </div>
          <div class="mt-10 space-y-3">
            <details v-for="q in FAQ" :key="q" v-reveal class="faq card group">
              <summary class="flex cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 font-bold">
                {{ L(`faq.q${q}`) }}
                <span class="faq-icon grid size-8 shrink-0 place-items-center rounded-full bg-surface-2 text-muted transition duration-300 group-open:rotate-180 group-open:bg-primary-soft group-open:text-primary-strong">
                  <ChevronDown class="size-4" />
                </span>
              </summary>
              <p class="faq-a px-5 pb-5 leading-relaxed text-muted">{{ L(`faq.a${q}`) }}</p>
            </details>
          </div>
        </div>
      </section>

      <!-- ===== Yakuniy chaqiriq ===== -->
      <section class="mx-auto max-w-6xl px-4 py-16 sm:px-6 md:py-24">
        <div v-reveal class="cta relative overflow-hidden rounded-[2rem] px-6 py-14 text-center sm:px-12 md:py-20">
          <div class="cta-shine" aria-hidden="true" />
          <div class="cta-glow" aria-hidden="true" />
          <span v-for="n in 8" :key="n" class="spark" :style="{ '--n': n }" aria-hidden="true" />
          <h2 class="relative text-[clamp(2rem,5vw,3.2rem)] font-extrabold tracking-tight">{{ L('cta.title') }}</h2>
          <p class="relative mx-auto mt-4 max-w-lg text-lg text-white/80">{{ L('cta.text') }}</p>
          <RouterLink :to="primaryTo" class="cta-btn shine group relative mt-8 inline-flex items-center gap-2 rounded-2xl bg-white px-7 py-3.5 text-base font-bold text-[#2f5a4a] shadow-float transition hover:-translate-y-0.5">
            {{ auth.isAuthed ? L('nav.openApp') : L('cta.button') }}
            <ArrowRight class="size-5 transition-transform duration-300 group-hover:translate-x-1" />
          </RouterLink>
        </div>
      </section>
    </main>

    <footer class="relative z-[1] border-t border-line">
      <div class="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <AppLogo />
          <p class="mt-2 text-sm text-muted">{{ L('footer.tagline') }}</p>
        </div>
        <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-semibold text-muted">
          <button class="hover:text-ink" @click="go('features')">{{ L('nav.features') }}</button>
          <button class="hover:text-ink" @click="go('faq')">{{ L('nav.faq') }}</button>
          <RouterLink v-if="!auth.isAuthed" to="/login" class="hover:text-ink">{{ L('nav.login') }}</RouterLink>
          <RouterLink v-if="!auth.isAuthed" to="/register" class="hover:text-ink">{{ L('footer.register') }}</RouterLink>
          <span class="flex items-center gap-2 sm:hidden">
            <LanguageSwitch compact />
            <button
              class="icon-btn"
              :aria-label="ui.dark ? t('theme.toLight') : t('theme.toDark')"
              @click="ui.setDark(!ui.dark)"
            >
              <Sun v-if="ui.dark" class="size-5" />
              <Moon v-else class="size-5" />
            </button>
          </span>
        </div>
      </div>
      <p class="pb-8 text-center text-xs text-muted">{{ L('footer.rights', { year }) }}</p>
    </footer>
  </div>
</template>

<style scoped>
/* ================= Yuqori panel ================= */
.topbar {
  border-bottom: 1px solid transparent;
  background: color-mix(in oklab, var(--bg) 55%, transparent);
  backdrop-filter: blur(14px) saturate(1.4);
  transition: background-color 0.3s, border-color 0.3s, box-shadow 0.3s;
}
.topbar.is-scrolled {
  background: color-mix(in oklab, var(--bg) 82%, transparent);
  border-bottom-color: color-mix(in oklab, var(--line) 70%, transparent);
  box-shadow: 0 8px 30px -18px rgb(0 0 0 / 0.35);
}
.scroll-bar {
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  transform-origin: left;
  transform: scaleX(var(--p, 0));
  background: linear-gradient(90deg, var(--primary), #5aa6a2, var(--accent));
}

/* Juda tor ekranda logotip yozuvisiz — tugmalarga joy */
@media (max-width: 359px) {
  .brand :deep(span:last-child) {
    display: none;
  }
}

.nav-link {
  position: relative;
  border-radius: 0.75rem;
  padding: 0.5rem 0.75rem;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--muted);
  transition: color 0.15s, background-color 0.15s;
}
.nav-link::after {
  content: '';
  position: absolute;
  left: 0.75rem;
  right: 0.75rem;
  bottom: 0.3rem;
  height: 2px;
  border-radius: 2px;
  background: var(--primary);
  transform: scaleX(0);
  transition: transform 0.25s ease;
}
.nav-link:hover {
  color: var(--ink);
}
.nav-link:hover::after {
  transform: scaleX(1);
}

.spin-enter-active,
.spin-leave-active {
  transition: transform 0.25s ease, opacity 0.25s ease;
}
.spin-enter-from {
  transform: rotate(-90deg) scale(0.6);
  opacity: 0;
}
.spin-leave-to {
  transform: rotate(90deg) scale(0.6);
  opacity: 0;
}

/* ================= Tugmalar ================= */
.shine {
  position: relative;
  overflow: hidden;
  isolation: isolate;
}
.shine::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: -1;
  background: linear-gradient(110deg, transparent 30%, rgb(255 255 255 / 0.35) 50%, transparent 70%);
  transform: translateX(-120%);
  transition: transform 0.7s ease;
}
.shine:hover::after {
  transform: translateX(120%);
}
.glow {
  box-shadow: 0 10px 30px -10px color-mix(in oklab, var(--primary) 70%, transparent);
}
.glow:hover {
  box-shadow: 0 14px 40px -10px color-mix(in oklab, var(--primary) 85%, transparent);
}
.ghost-pill {
  border: 1px solid var(--line);
  background: var(--glass);
}

/* ================= Hero ================= */
.hero-grid {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    linear-gradient(to right, color-mix(in oklab, var(--ink) 6%, transparent) 1px, transparent 1px),
    linear-gradient(to bottom, color-mix(in oklab, var(--ink) 6%, transparent) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(ellipse 70% 60% at 50% 30%, black, transparent 75%);
}
.hero-spot {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: radial-gradient(28rem 28rem at var(--hx, 70%) var(--hy, 30%), color-mix(in oklab, var(--primary) 14%, transparent), transparent 70%);
  transition: background-position 0.2s;
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.6rem;
  border-radius: 9999px;
  border: 1px solid var(--line);
  background: var(--glass);
  padding: 0.4rem 0.9rem;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  color: var(--muted);
  box-shadow: var(--shadow-sm);
  backdrop-filter: blur(8px);
}

.title-accent {
  background: linear-gradient(100deg, var(--primary-strong), var(--primary) 30%, #5aa6a2 50%, var(--accent) 70%, var(--primary-strong));
  background-size: 220% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  padding-bottom: 0.08em;
  animation: shimmer 8s linear infinite;
}
@keyframes shimmer {
  to {
    background-position: -220% 0;
  }
}

.phone-glow {
  position: absolute;
  inset: 8% 4%;
  border-radius: 3rem;
  background: conic-gradient(from 0deg, var(--primary), #5aa6a2, #9c8cc8, var(--accent), var(--primary));
  filter: blur(48px);
  opacity: 0.35;
  animation: rotate 14s linear infinite;
}
.dark .phone-glow {
  opacity: 0.45;
}
@keyframes rotate {
  to {
    transform: rotate(360deg);
  }
}

.tilt {
  position: relative;
  transform: perspective(1100px) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg));
  transform-style: preserve-3d;
  transition: transform 0.35s cubic-bezier(0.2, 0.7, 0.2, 1);
}

.phone {
  position: relative;
  border-radius: 2.25rem;
  border: 1px solid var(--line);
  background: color-mix(in oklab, var(--bg) 92%, var(--surface));
  padding: 1.25rem;
  box-shadow: var(--shadow-lg), 0 0 0 8px color-mix(in oklab, var(--surface) 70%, transparent);
}
.dark .phone {
  background: linear-gradient(170deg, #121c19, #0c1412);
  box-shadow:
    var(--shadow-lg),
    0 0 0 8px rgb(255 255 255 / 0.03),
    0 0 0 9px rgb(255 255 255 / 0.06);
}
.avatar {
  background: linear-gradient(135deg, var(--primary), #5aa6a2);
}

.ring-fill {
  stroke-dasharray: 56.5 94.2;
  animation: ring 1.6s 0.4s cubic-bezier(0.2, 0.7, 0.2, 1) backwards;
}
@keyframes ring {
  from {
    stroke-dasharray: 0 94.2;
  }
}

.check.is-done {
  animation: pop 0.55s cubic-bezier(0.3, 1.6, 0.5, 1) backwards;
  animation-delay: calc(700ms + var(--i) * 220ms);
  box-shadow: 0 0 0 0 var(--c);
}
.habit-row {
  animation: rise 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) backwards;
  animation-delay: calc(250ms + var(--i) * 110ms);
}
@keyframes pop {
  0% {
    transform: scale(0.3);
    opacity: 0;
  }
  60% {
    box-shadow: 0 0 0 7px color-mix(in oklab, var(--c, var(--primary)) 0%, transparent);
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}
@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
}
.flame {
  animation: flicker 2.4s ease-in-out infinite;
  transform-origin: 50% 90%;
}
@keyframes flicker {
  0%,
  100% {
    transform: scale(1) rotate(0deg);
  }
  30% {
    transform: scale(1.12) rotate(-6deg);
  }
  60% {
    transform: scale(0.95) rotate(4deg);
  }
}

.float-card {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 0.65rem;
  border-radius: 1.25rem;
  border: 1px solid var(--line);
  background: var(--glass);
  padding: 0.6rem 0.75rem 0.6rem 0.6rem;
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(12px);
  transform: translateZ(40px);
  animation: bob var(--f, 6s) ease-in-out infinite;
  animation-delay: var(--delay, 0s);
}
@keyframes bob {
  0%,
  100% {
    translate: 0 0;
  }
  50% {
    translate: 0 -9px;
  }
}

/* ================= Raqamlar ================= */
.facts {
  overflow: hidden;
}
.fact {
  padding: 1.4rem 1.5rem;
}
.fact + .fact {
  border-left: 1px solid var(--line);
}
@media (max-width: 1023px) {
  .fact:nth-child(3) {
    border-left: 0;
  }
  .fact:nth-child(n + 3) {
    border-top: 1px solid var(--line);
  }
}
.fact-num {
  font-size: clamp(2rem, 4vw, 2.6rem);
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  background: linear-gradient(135deg, var(--primary-strong), #5aa6a2);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

/* ================= Odatlar lentasi ================= */
.marquee {
  mask-image: linear-gradient(90deg, transparent, black 12%, black 88%, transparent);
}
.marquee-row {
  overflow: hidden;
}
/* Ikki bir xil guruh: -50% siljiganda ikkinchisi birinchisining o'rnida — uzilishsiz */
.marquee-track {
  display: flex;
  width: max-content;
  animation: scroll-x var(--dur, 100s) linear infinite;
}
.marquee-group {
  display: flex;
  gap: 0.75rem;
  padding-right: 0.75rem;
}
.marquee-row.reverse .marquee-track {
  animation-direction: reverse;
}
.marquee:hover .marquee-track {
  animation-play-state: paused;
}
@keyframes scroll-x {
  to {
    transform: translateX(-50%);
  }
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  white-space: nowrap;
  border-radius: 9999px;
  border: 1px solid color-mix(in oklab, var(--c) 30%, var(--line));
  background: color-mix(in oklab, var(--c) 9%, var(--glass));
  padding: 0.55rem 1rem 0.55rem 0.8rem;
  font-size: 0.9rem;
  font-weight: 650;
  transition: transform 0.2s, background-color 0.2s;
}
.chip:hover {
  transform: translateY(-2px);
  background: color-mix(in oklab, var(--c) 18%, var(--glass));
}

/* ================= Kartalar ================= */
.landing .card {
  position: relative;
  border: 1px solid transparent;
  background:
    var(--card-bg) padding-box,
    var(--card-edge) border-box;
}
.dark .landing .card {
  background:
    var(--card-bg) padding-box,
    var(--card-edge) border-box;
}
.lift {
  transition:
    transform 0.35s cubic-bezier(0.2, 0.7, 0.2, 1),
    box-shadow 0.35s;
}
.lift:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
}
/* Kursor nuri */
.spot {
  overflow: hidden;
}
.spot::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.35s;
  background: radial-gradient(22rem circle at var(--mx, 50%) var(--my, 0%), color-mix(in oklab, var(--c, var(--primary)) 16%, transparent), transparent 60%);
}
.spot:hover::before {
  opacity: 1;
}
.spot > * {
  position: relative;
}

.band {
  position: relative;
  background: color-mix(in oklab, var(--surface) 45%, transparent);
  border-block: 1px solid color-mix(in oklab, var(--line) 70%, transparent);
}
.dark .band {
  background: linear-gradient(180deg, rgb(111 179 150 / 0.045), rgb(156 140 200 / 0.04));
  border-color: rgb(255 255 255 / 0.05);
}

.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--primary);
}
.eyebrow::before {
  content: '';
  width: 1.25rem;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--primary), var(--accent));
}
.section-head {
  text-align: center;
}
.section-title {
  margin-top: 0.75rem;
  font-size: clamp(1.75rem, 3.6vw, 2.6rem);
  font-weight: 800;
  line-height: 1.12;
  letter-spacing: -0.02em;
}
.section-lead {
  margin: 1rem auto 0;
  max-width: 36rem;
  font-size: 1.125rem;
  color: var(--muted);
}

.icon-tile {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  border-radius: 1rem;
  color: var(--c);
  background: color-mix(in oklab, var(--c) 16%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in oklab, var(--c) 22%, transparent);
  transition: transform 0.4s cubic-bezier(0.3, 1.6, 0.5, 1);
}
.icon-tile.small {
  width: 2.6rem;
  height: 2.6rem;
  border-radius: 0.85rem;
}
.lift:hover .icon-tile {
  transform: rotate(-8deg) scale(1.08);
}

/* Issiqlik xaritasi kataklari ketma-ket yonadi */
.reveal.is-in .heat span {
  animation: cell 0.45s cubic-bezier(0.3, 1.5, 0.5, 1) backwards;
  animation-delay: calc(200ms + var(--i) * 9ms);
}
@keyframes cell {
  from {
    transform: scale(0);
    opacity: 0;
  }
}

/* Qoralama varaqlari */
.note {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  width: 5.2rem;
  height: 5.6rem;
  padding: 0.7rem 0.6rem;
  border-radius: 0.8rem;
  background: color-mix(in oklab, var(--c) 22%, var(--surface));
  border: 1px solid color-mix(in oklab, var(--c) 35%, transparent);
  transform: rotate(var(--r));
  box-shadow: var(--shadow-sm);
  transition: transform 0.4s cubic-bezier(0.3, 1.6, 0.5, 1);
}
.note-line {
  height: 0.35rem;
  border-radius: 9999px;
  background: color-mix(in oklab, var(--c) 55%, var(--surface));
}
.lift:hover .note {
  transform: rotate(calc(var(--r) * -2)) translateY(calc(var(--i) * -3px - 4px));
}

/* Moliya kartasi: ustunchalar pastdan o'sadi */
.mini-bars {
  width: 11rem;
}
.mini-bar {
  flex: 1;
  border-radius: 5px 5px 2px 2px;
  background: linear-gradient(180deg, color-mix(in oklab, var(--fin-out) 65%, white), var(--fin-out));
  transform-origin: bottom;
}
.mini-bar:nth-child(6) {
  background: linear-gradient(180deg, color-mix(in oklab, var(--fin-in) 65%, white), var(--fin-in));
}
.reveal.is-in .mini-bar {
  animation: grow-y 0.7s cubic-bezier(0.2, 0.8, 0.2, 1) backwards;
  animation-delay: calc(250ms + var(--i) * 70ms);
}
@keyframes grow-y {
  from {
    transform: scaleY(0);
  }
}

/* ================= Moliya bo'limi ================= */
.money-glow {
  position: absolute;
  inset: 10% 0;
  pointer-events: none;
  background:
    radial-gradient(30rem 20rem at 25% 50%, color-mix(in oklab, var(--accent) 14%, transparent), transparent 70%),
    radial-gradient(24rem 18rem at 80% 40%, color-mix(in oklab, var(--primary) 10%, transparent), transparent 70%);
}
.money-hero {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  padding: 1.25rem 1.25rem 1.1rem;
  color: white;
  background: linear-gradient(125deg, #3d6b5a, #2f5a4a 35%, #3a7486 65%, #5b5a9a);
  background-size: 200% 200%;
  animation: pan 14s ease-in-out infinite alternate;
}
.money-shine {
  position: absolute;
  inset: -60%;
  z-index: -1;
  background: conic-gradient(from 0deg, transparent 0 70%, rgb(255 255 255 / 0.13) 80%, transparent 90%);
  animation: rotate 12s linear infinite;
}
.money-pill {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  min-width: 0;
  border-radius: 0.8rem;
  border: 1px solid rgb(255 255 255 / 0.14);
  background: rgb(255 255 255 / 0.1);
  padding: 0.45rem 0.6rem;
  font-weight: 700;
  white-space: nowrap;
  color: rgb(255 255 255 / 0.85);
}
.money-pill b {
  color: white;
}
.money-pill .dot {
  width: 0.5rem;
  height: 0.5rem;
  flex-shrink: 0;
  border-radius: 9999px;
}
.money-pill .dot.in {
  background: #8fd6b4;
}
.money-pill .dot.out {
  background: #f4a58f;
}
@media (max-width: 420px) {
  .money-pill {
    gap: 0.3rem;
    padding: 0.45rem 0.5rem;
    font-size: 0.68rem;
  }
}
/* Halqa bo'laklari ko'ringanda chiziladi */
.mseg {
  stroke-dasharray: 0 calc(var(--c) * 1px);
  transition: stroke-dasharray 1s cubic-bezier(0.2, 0.7, 0.2, 1);
  transition-delay: calc(300ms + var(--i) * 120ms);
}
.reveal.is-in .mseg {
  stroke-dasharray: calc(var(--len) * 1px) calc(var(--c) * 1px);
}
.mtrack {
  height: 0.35rem;
  overflow: hidden;
  border-radius: 9999px;
  background: var(--surface-2);
}
.mfill {
  height: 100%;
  border-radius: inherit;
  background: var(--c);
  transform-origin: left;
}
.reveal.is-in .mfill {
  animation: grow-x 0.9s cubic-bezier(0.2, 0.8, 0.2, 1) backwards;
  animation-delay: calc(400ms + var(--i) * 120ms);
}
@keyframes grow-x {
  from {
    transform: scaleX(0);
  }
}
.money-toast {
  animation:
    bob var(--f, 6s) ease-in-out infinite,
    toast-in 0.6s 1.2s cubic-bezier(0.3, 1.5, 0.5, 1) backwards;
}
@keyframes toast-in {
  from {
    opacity: 0;
    scale: 0.6;
  }
}

/* ================= Kun rejasi ================= */
.plan-bar {
  background: linear-gradient(90deg, var(--primary), #5aa6a2);
  transition: width 0.6s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.task {
  transition: background-color 0.4s, opacity 0.4s;
}
.task-check {
  border-color: var(--line);
  color: transparent;
  transition: all 0.35s cubic-bezier(0.3, 1.6, 0.5, 1);
}
.task-title {
  background: linear-gradient(currentColor, currentColor) no-repeat 0 55% / 0 1.5px;
  transition: background-size 0.45s ease, color 0.3s;
}
.task.is-done .task-check {
  border-color: var(--primary);
  background: var(--primary);
  color: var(--on-primary);
  transform: scale(1.08);
}
.task.is-done .task-title {
  color: var(--muted);
  background-size: 100% 1.5px;
}
.task.is-moved {
  opacity: 0.6;
  background: color-mix(in oklab, var(--accent) 7%, transparent);
}
.chip-enter-active,
.chip-leave-active {
  transition: all 0.35s cubic-bezier(0.3, 1.6, 0.5, 1);
}
.chip-enter-from,
.chip-leave-to {
  opacity: 0;
  transform: translateX(8px) scale(0.8);
}

/* ================= Usul ================= */
.quote {
  border-left: 4px solid var(--primary);
  border-radius: 0 1rem 1rem 0;
  background: linear-gradient(90deg, var(--primary-soft), color-mix(in oklab, var(--primary-soft) 30%, transparent));
  padding: 1.25rem 1.5rem;
}
.step-num {
  display: grid;
  place-items: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: 9999px;
  font-size: 0.875rem;
  font-weight: 800;
  color: white;
  background: linear-gradient(135deg, var(--primary), #5aa6a2);
  box-shadow: 0 6px 16px -6px color-mix(in oklab, var(--primary) 80%, transparent);
}
.step-ghost {
  position: absolute !important;
  right: 0.75rem;
  top: -0.75rem;
  font-size: 5.5rem;
  font-weight: 800;
  line-height: 1;
  color: color-mix(in oklab, var(--primary) 9%, transparent);
  transition: transform 0.4s, color 0.4s;
}
.step:hover .step-ghost {
  transform: translateY(6px);
  color: color-mix(in oklab, var(--primary) 16%, transparent);
}

/* ================= Fokus ================= */
.focus-halo {
  position: absolute;
  width: min(400px, 92vw);
  aspect-ratio: 1;
  border-radius: 9999px;
  background: radial-gradient(closest-side, color-mix(in oklab, var(--primary) 32%, transparent), transparent);
  animation: breathe 5s ease-in-out infinite;
}
@keyframes breathe {
  50% {
    transform: scale(1.1);
    opacity: 0.7;
  }
}
.orbit {
  position: absolute;
  width: min(360px, 88vw);
  aspect-ratio: 1;
  border-radius: 9999px;
  border: 1px dashed color-mix(in oklab, var(--primary) 30%, transparent);
  animation: rotate 30s linear infinite;
}
.orbit span {
  position: absolute;
  width: 0.6rem;
  height: 0.6rem;
  border-radius: 9999px;
  background: var(--accent);
  box-shadow: 0 0 12px var(--accent);
}
.orbit span:nth-child(1) {
  top: -0.3rem;
  left: calc(50% - 0.3rem);
}
.orbit span:nth-child(2) {
  bottom: 14%;
  left: 3%;
  background: #5aa6a2;
  box-shadow: 0 0 12px #5aa6a2;
}
.orbit span:nth-child(3) {
  bottom: 14%;
  right: 3%;
  width: 0.4rem;
  height: 0.4rem;
  background: #9c8cc8;
  box-shadow: 0 0 12px #9c8cc8;
}

/* ================= Savollar ================= */
.faq summary::-webkit-details-marker {
  display: none;
}
.faq[open] {
  box-shadow: var(--shadow-lg);
}
.faq[open] .faq-a {
  animation: rise 0.4s ease backwards;
}

/* ================= Yakuniy chaqiriq ================= */
.cta {
  background: linear-gradient(125deg, #3d6b5a, #2f5a4a 35%, #3a7486 65%, #5b5a9a);
  background-size: 200% 200%;
  color: white;
  animation: pan 14s ease-in-out infinite alternate;
  box-shadow: 0 30px 80px -30px rgb(47 90 74 / 0.7);
}
@keyframes pan {
  to {
    background-position: 100% 100%;
  }
}
.cta-shine {
  position: absolute;
  inset: -60%;
  background: conic-gradient(from 0deg, transparent 0 70%, rgb(255 255 255 / 0.14) 80%, transparent 90%);
  animation: rotate 12s linear infinite;
}
.cta-glow {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(24rem 16rem at 85% 10%, rgb(255 255 255 / 0.16), transparent 70%),
    radial-gradient(20rem 14rem at 10% 100%, rgb(227 155 107 / 0.3), transparent 70%);
}
.spark {
  position: absolute;
  width: 4px;
  height: 4px;
  border-radius: 9999px;
  background: white;
  box-shadow: 0 0 10px 2px rgb(255 255 255 / 0.7);
  top: calc(10% + (var(--n) * 37%) % 80%);
  left: calc(5% + (var(--n) * 53%) % 90%);
  opacity: 0;
  animation: twinkle 3.2s ease-in-out infinite;
  animation-delay: calc(var(--n) * -0.45s);
}
@keyframes twinkle {
  50% {
    opacity: 0.9;
    transform: scale(1.4);
  }
}
.cta-btn::after {
  background: linear-gradient(110deg, transparent 30%, rgb(61 107 90 / 0.18) 50%, transparent 70%);
}

/* ================= Paydo bo'lish ================= */
.reveal {
  opacity: 0;
  transform: translateY(22px);
  filter: blur(4px);
  transition:
    opacity 0.8s cubic-bezier(0.2, 0.7, 0.2, 1),
    transform 0.8s cubic-bezier(0.2, 0.7, 0.2, 1),
    filter 0.8s cubic-bezier(0.2, 0.7, 0.2, 1);
  transition-delay: var(--d, 0ms);
}
.reveal.is-in {
  opacity: 1;
  transform: none;
  filter: none;
}
/* lift effekti reveal transitionini almashtirmasin */
.reveal.is-in.lift {
  transition:
    opacity 0.8s cubic-bezier(0.2, 0.7, 0.2, 1) var(--d, 0ms),
    filter 0.8s cubic-bezier(0.2, 0.7, 0.2, 1) var(--d, 0ms),
    transform 0.35s cubic-bezier(0.2, 0.7, 0.2, 1),
    box-shadow 0.35s;
}
.reveal.is-in.lift:hover {
  transform: translateY(-4px);
}

@media (prefers-reduced-motion: reduce) {
  .title-accent,
  .phone-glow,
  .float-card,
  .ring-fill,
  .check.is-done,
  .habit-row,
  .flame,
  .marquee-track,
  .focus-halo,
  .orbit,
  .cta,
  .cta-shine,
  .spark,
  .reveal.is-in .heat span,
  .reveal.is-in .mini-bar,
  .reveal.is-in .mfill,
  .money-hero,
  .money-shine,
  .money-toast {
    animation: none !important;
  }
  .mseg {
    transition: none;
  }
  .reveal {
    opacity: 1;
    transform: none;
    filter: none;
    transition: none;
  }
}
</style>
