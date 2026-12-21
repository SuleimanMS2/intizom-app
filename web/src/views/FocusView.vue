<script setup lang="ts">
import { CircleHelp, Link2, Maximize2, Minimize2, Pause, Play, RotateCcw, Settings2, SkipForward, X } from '@lucide/vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api/client'
import type { FocusStats } from '@/api/types'
import FocusLinkPicker from '@/components/FocusLinkPicker.vue'
import FocusRing from '@/components/FocusRing.vue'
import FocusSettingsDialog from '@/components/FocusSettingsDialog.vue'
import { todayISO } from '@/lib/date'
import { useFocus, type FocusMode } from '@/stores/focus'

const { t } = useI18n()
const focus = useFocus()

const MODES: { key: FocusMode; label: string }[] = [
  { key: 'focus', label: 'focus.modeFocus' },
  { key: 'short', label: 'focus.modeShort' },
  { key: 'long', label: 'focus.modeLong' },
]
/** Disk ranglari: ikkala mavzuda ham oq matn o'qiladigan to'q tuslar */
const COLORS: Record<FocusMode, string> = { focus: '#3d6b5a', short: '#3a7486', long: '#5a5c8f' }
const color = computed(() => COLORS[focus.mode])

const settingsOpen = ref(false)
const pickerOpen = ref(false)

// ---------- "?" izohi: kursor ustiga kelganda, fokusda yoki bosilganda ----------
const tipOpen = ref(false)
// Sichqonchada hover yetarli; sensorli ekranda bosish bilan ochiladi/yopiladi
const canHover = window.matchMedia('(hover: hover)').matches
function onTipClick() {
  if (!canHover) tipOpen.value = !tipOpen.value
}
function closeTip() {
  tipOpen.value = false
}
const tipText = computed(() => {
  const s = focus.settings
  if (focus.mode === 'short') return t('focus.tipShort', { n: s.short })
  if (focus.mode === 'long') return t('focus.tipLong', { n: s.long, every: s.longEvery })
  return t('focus.tipFocus', { n: s.focus, b: s.short })
})

// ---------- Bugungi natija ----------
const stats = ref<FocusStats | null>(null)
async function loadStats() {
  try {
    stats.value = await api<FocusStats>('/focus/stats', { query: { today: todayISO() } })
  } catch {
    /* ko'rsatmasak ham bo'ladi */
  }
}
watch(() => focus.completedTick, loadStats)

// Sikl nuqtalari: uzoq tanaffusgacha nechta pomodoro qoldi
const cycleDone = computed(() => {
  const every = focus.settings.longEvery
  const c = focus.cycle % every
  // Uzoq tanaffus paytida — barcha nuqtalar to'la
  return focus.mode === 'long' || (c === 0 && focus.cycle > 0 && focus.mode !== 'focus') ? every : c
})

// ---------- To'liq ekranli fokus rejimi ----------
const studyOpen = ref(false)
const studyEl = ref<HTMLElement | null>(null)
let wakeLock: { release: () => Promise<void> } | null = null

async function lockScreen() {
  try {
    const nav = navigator as Navigator & { wakeLock?: { request: (t: 'screen') => Promise<{ release: () => Promise<void> }> } }
    if (nav.wakeLock && !wakeLock) wakeLock = await nav.wakeLock.request('screen')
  } catch {
    /* qurilma ruxsat bermasa — ekran o'z vaqtida o'chadi */
  }
}
function unlockScreen() {
  void wakeLock?.release().catch(() => {})
  wakeLock = null
}

async function openStudy() {
  studyOpen.value = true
  await nextTick()
  try {
    await studyEl.value?.requestFullscreen?.()
  } catch {
    /* iOS va ba'zi brauzerlarda to'liq ekran yo'q — oyna baribir butun sahifani egallaydi */
  }
  void lockScreen()
}
function closeStudy() {
  studyOpen.value = false
  unlockScreen()
  if (document.fullscreenElement) void document.exitFullscreen().catch(() => {})
}
function onFullscreenChange() {
  // Esc bilan to'liq ekrandan chiqilsa — rejim ham yopiladi
  if (!document.fullscreenElement && studyOpen.value) closeStudy()
}
function onVisibility() {
  // Ekran qulfi tab yashiringanda bekor bo'ladi — qaytganda yana so'raymiz
  if (document.visibilityState === 'visible' && studyOpen.value) {
    wakeLock = null
    void lockScreen()
  }
}

// ---------- Klaviatura: probel — boshlash/pauza ----------
function onKey(e: KeyboardEvent) {
  const el = e.target as HTMLElement | null
  if (el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON'].includes(el.tagName))) return
  if (settingsOpen.value || pickerOpen.value) return
  if (e.code === 'Space') {
    e.preventDefault()
    focus.toggle()
  } else if (e.key === 'Escape' && studyOpen.value) closeStudy()
}

onMounted(() => {
  void loadStats()
  window.addEventListener('keydown', onKey)
  document.addEventListener('click', closeTip)
  document.addEventListener('fullscreenchange', onFullscreenChange)
  document.addEventListener('visibilitychange', onVisibility)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  document.removeEventListener('click', closeTip)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  document.removeEventListener('visibilitychange', onVisibility)
  if (studyOpen.value) closeStudy()
})
</script>

<template>
  <div class="space-y-6">
    <header class="flex items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-extrabold tracking-tight sm:text-3xl">{{ t('focus.title') }}</h1>
        <p class="mt-1 text-sm text-muted">{{ t('focus.subtitle') }}</p>
      </div>
      <button class="icon-btn shrink-0" :aria-label="t('focus.settings')" :title="t('focus.settings')" @click="settingsOpen = true">
        <Settings2 class="size-5" />
      </button>
    </header>

    <div class="flex flex-col items-center">
      <!-- Rejim -->
      <!-- Tor telefonda uchta teng ustun (kerak bo'lsa ikki qatorga o'raladi) -->
      <div class="grid w-full max-w-sm grid-cols-3 rounded-2xl bg-surface-2 p-1 sm:inline-flex sm:w-auto sm:max-w-none" role="tablist">
        <button
          v-for="m in MODES"
          :key="m.key"
          role="tab"
          :aria-selected="focus.mode === m.key"
          class="rounded-xl px-2 py-1.5 text-[13px] font-semibold leading-tight transition sm:whitespace-nowrap sm:px-4 sm:text-sm"
          :class="focus.mode === m.key ? 'bg-surface text-ink shadow-soft' : 'text-muted hover:text-ink'"
          @click="focus.setMode(m.key)"
        >
          {{ t(m.label) }}
        </button>
      </div>

      <!-- Halqa -->
      <div class="relative mt-8">
        <FocusRing :progress="focus.progress" :color="color">
          <!-- Halqa kengligining ~19% — raqamlar ichki chiziqdan yetarli uzoqda turadi -->
          <span class="text-[length:19cqw] font-extrabold leading-none tabular-nums tracking-tight">{{ focus.clock }}</span>
          <span class="mt-[3cqw] text-[length:max(0.875rem,5cqw)] font-medium text-white/80">{{ t(MODES.find((m) => m.key === focus.mode)!.label) }}</span>
          <button
            class="mt-2 grid size-8 place-items-center rounded-full text-white/70 transition hover:bg-white/10 hover:text-white"
            :aria-label="t('focus.whatIs')"
            :aria-expanded="tipOpen"
            aria-describedby="focus-tip"
            @mouseenter="tipOpen = true"
            @mouseleave="tipOpen = false"
            @focus="tipOpen = true"
            @blur="tipOpen = false"
            @click.stop="onTipClick"
          >
            <CircleHelp class="size-5" />
          </button>
        </FocusRing>
        <Transition name="fade">
          <div
            v-show="tipOpen"
            id="focus-tip"
            role="tooltip"
            class="absolute left-1/2 top-[72%] z-10 w-72 max-w-[85vw] -translate-x-1/2 rounded-2xl border border-line bg-surface p-4 text-sm leading-relaxed text-ink shadow-float"
          >
            {{ tipText }}
          </div>
        </Transition>
      </div>

      <!-- Sikl -->
      <div class="mt-5 flex items-center gap-1.5" :aria-label="t('focus.cycle', { n: cycleDone, total: focus.settings.longEvery })">
        <span
          v-for="i in focus.settings.longEvery"
          :key="i"
          class="size-2 rounded-full transition-colors"
          :class="i <= cycleDone ? 'bg-primary' : 'bg-line'"
        />
      </div>

      <!-- Boshqaruv -->
      <div class="mt-5 flex items-center gap-5">
        <button class="ctrl" :aria-label="t('focus.reset')" :title="t('focus.reset')" :disabled="!focus.started" @click="focus.reset()">
          <RotateCcw class="size-5" />
        </button>
        <button
          class="grid size-20 place-items-center rounded-full text-white shadow-float transition active:scale-95"
          :style="{ background: color }"
          :aria-label="focus.running ? t('focus.pause') : t('focus.start')"
          @click="focus.toggle()"
        >
          <Pause v-if="focus.running" class="size-8" fill="currentColor" />
          <Play v-else class="size-8 translate-x-0.5" fill="currentColor" />
        </button>
        <button class="ctrl" :aria-label="t('focus.skip')" :title="t('focus.skip')" @click="focus.skip()">
          <SkipForward class="size-5" />
        </button>
      </div>

      <!-- Nima ustida ishlaysiz -->
      <button
        class="mt-7 flex max-w-full items-center gap-2 rounded-full border border-line bg-surface px-4 py-2 text-sm font-semibold transition hover:bg-surface-2"
        @click="pickerOpen = true"
      >
        <Link2 class="size-4 shrink-0 text-muted" />
        <span class="truncate" :class="focus.link ? '' : 'text-muted'">{{ focus.link ? focus.link.label : t('focus.linkPlaceholder') }}</span>
        <X
          v-if="focus.link"
          class="size-4 shrink-0 text-muted hover:text-ink"
          role="button"
          :aria-label="t('focus.linkClear')"
          @click.stop="focus.setLink(null)"
        />
      </button>

      <button class="btn btn-soft mt-3" @click="openStudy">
        <Maximize2 class="size-4" /> {{ t('focus.study') }}
      </button>

      <p v-if="stats" class="mt-6 text-sm text-muted">
        {{ t('focus.todaySummary', { n: stats.today.count, m: stats.today.minutes }) }}
      </p>
    </div>

    <FocusSettingsDialog :open="settingsOpen" @close="settingsOpen = false" />
    <FocusLinkPicker :open="pickerOpen" @close="pickerOpen = false" />

    <!-- Fokus rejimi: butun ekran, faqat taymer -->
    <Teleport to="body">
      <Transition name="fade">
        <div
          v-if="studyOpen"
          ref="studyEl"
          class="fixed inset-0 z-[70] flex flex-col items-center justify-center px-6 text-white transition-colors duration-500"
          :style="{ background: color }"
          role="dialog"
          aria-modal="true"
          :aria-label="t('focus.study')"
        >
          <button
            class="absolute right-4 top-4 grid size-11 place-items-center rounded-full text-white/80 transition hover:bg-white/10 hover:text-white"
            :style="{ marginTop: 'env(safe-area-inset-top)' }"
            :aria-label="t('focus.studyExit')"
            :title="t('focus.studyExit')"
            @click="closeStudy"
          >
            <Minimize2 class="size-6" />
          </button>

          <p class="text-lg font-semibold text-white/75">{{ t(MODES.find((m) => m.key === focus.mode)!.label) }}</p>
          <p class="mt-2 text-[clamp(5rem,24vw,14rem)] font-extrabold leading-none tabular-nums tracking-tight">{{ focus.clock }}</p>
          <p v-if="focus.link" class="mt-4 max-w-full truncate text-lg text-white/85">{{ focus.link.label }}</p>

          <div class="mt-6 h-1.5 w-full max-w-md overflow-hidden rounded-full bg-white/15">
            <div class="h-full rounded-full bg-white/85 transition-[width] duration-300" :style="{ width: `${focus.progress * 100}%` }" />
          </div>

          <div class="mt-10 flex items-center gap-6">
            <button class="ctrl-light" :aria-label="t('focus.reset')" :disabled="!focus.started" @click="focus.reset()">
              <RotateCcw class="size-6" />
            </button>
            <button
              class="grid size-24 place-items-center rounded-full bg-white transition active:scale-95"
              :style="{ color }"
              :aria-label="focus.running ? t('focus.pause') : t('focus.start')"
              @click="focus.toggle()"
            >
              <Pause v-if="focus.running" class="size-10" fill="currentColor" />
              <Play v-else class="size-10 translate-x-1" fill="currentColor" />
            </button>
            <button class="ctrl-light" :aria-label="t('focus.skip')" @click="focus.skip()">
              <SkipForward class="size-6" />
            </button>
          </div>
          <p class="mt-8 text-sm text-white/60 max-sm:hidden">{{ t('focus.studyHint') }}</p>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.ctrl {
  display: grid;
  place-items: center;
  width: 3.5rem;
  height: 3.5rem;
  border-radius: 9999px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink);
  transition: background-color 0.15s, opacity 0.15s;
}
.ctrl:hover:not(:disabled) {
  background: var(--surface-2);
}
.ctrl:disabled {
  opacity: 0.45;
}
.ctrl-light {
  display: grid;
  place-items: center;
  width: 4rem;
  height: 4rem;
  border-radius: 9999px;
  border: 1px solid rgb(255 255 255 / 0.3);
  color: white;
  transition: background-color 0.15s, opacity 0.15s;
}
.ctrl-light:hover:not(:disabled) {
  background: rgb(255 255 255 / 0.12);
}
.ctrl-light:disabled {
  opacity: 0.4;
}
</style>
