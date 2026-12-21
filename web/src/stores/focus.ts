/**
 * Fokus taymeri (pomodoro).
 *
 * Vaqt sanalgan soniyalar bilan emas, tugash vaqti (endAt) bilan hisoblanadi — brauzer fon tabini
 * sekinlashtirsa ham taymer orqada qolmaydi. Holat localStorage'da saqlanadi: sahifa yangilansa yoki
 * boshqa bo'limga o'tilsa ham taymer davom etadi; bir nechta tab bir-biri bilan sinxron.
 */
import { LocalNotifications } from '@capacitor/local-notifications'
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { api, errorMessage } from '@/api/client'
import type { FocusSession } from '@/api/types'
import { t } from '@/i18n'
import { todayISO } from '@/lib/date'
import { CHANNEL, ensureChannel, ensurePermission, FOCUS_NOTIFICATION_ID, isNative } from '@/lib/notify'
import { notifyDataChanged, playDing } from '@/lib/reminderBus'
import { useUi } from './ui'

export type FocusMode = 'focus' | 'short' | 'long'

export interface FocusSettings {
  focus: number
  short: number
  long: number
  /** Har nechta pomodorodan keyin uzoq tanaffus */
  longEvery: number
  autoBreak: boolean
  autoFocus: boolean
  sound: boolean
}

export interface FocusLink {
  kind: 'habit' | 'task'
  id: number
  label: string
}

interface PersistedState {
  mode: FocusMode
  running: boolean
  endAt: number | null
  remaining: number | null
  startedAt: string | null
  cycle: number
  link: FocusLink | null
}

const SETTINGS_KEY = 'intizom-focus-settings'
const STATE_KEY = 'intizom-focus-state'

export const FOCUS_DEFAULTS: FocusSettings = {
  focus: 25,
  short: 5,
  long: 15,
  longEvery: 4,
  autoBreak: false,
  autoFocus: false,
  sound: true,
}

export const FOCUS_LIMITS: Record<'focus' | 'short' | 'long' | 'longEvery', [number, number]> = {
  focus: [1, 180],
  short: [1, 60],
  long: [1, 90],
  longEvery: [2, 12],
}

function read<T>(key: string): T | null {
  try {
    const raw = localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : null
  } catch {
    return null
  }
}

function write(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    /* saqlab bo'lmasa ham taymer ishlaydi */
  }
}

const clamp = (n: number, [lo, hi]: [number, number]) => Math.min(hi, Math.max(lo, Math.round(Number(n) || lo)))

export const useFocus = defineStore('focus', () => {
  const ui = useUi()

  const settings = ref<FocusSettings>({ ...FOCUS_DEFAULTS, ...read<Partial<FocusSettings>>(SETTINGS_KEY) })
  const saved = read<PersistedState>(STATE_KEY)
  const mode = ref<FocusMode>(saved?.mode ?? 'focus')
  const running = ref(saved?.running ?? false)
  const endAt = ref<number | null>(saved?.endAt ?? null)
  const remaining = ref<number | null>(saved?.remaining ?? null)
  const startedAt = ref<string | null>(saved?.startedAt ?? null)
  const cycle = ref(saved?.cycle ?? 0)
  const link = ref<FocusLink | null>(saved?.link ?? null)
  const now = ref(Date.now())
  /** Shu qurilmada bugun yakunlangan pomodorolar (statistika sahifasidagi raqamni yangilash uchun) */
  const completedTick = ref(0)

  const durationOf = (m: FocusMode) => settings.value[m] * 60_000
  const duration = computed(() => durationOf(mode.value))
  const left = computed(() => {
    if (running.value && endAt.value) return Math.max(0, endAt.value - now.value)
    return remaining.value ?? duration.value
  })
  const progress = computed(() => (duration.value ? 1 - left.value / duration.value : 0))
  /** Taymer boshlanganmi (ishlayapti yoki pauzada) */
  const started = computed(() => running.value || remaining.value !== null)
  const clock = computed(() => {
    const total = Math.ceil(left.value / 1000)
    const h = Math.floor(total / 3600)
    const m = Math.floor((total % 3600) / 60)
    const s = total % 60
    return `${h ? `${h}:` : ''}${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  })

  function persist() {
    write(STATE_KEY, {
      mode: mode.value,
      running: running.value,
      endAt: endAt.value,
      remaining: remaining.value,
      startedAt: startedAt.value,
      cycle: cycle.value,
      link: link.value,
    } satisfies PersistedState)
  }

  watch(settings, (s) => write(SETTINGS_KEY, s), { deep: true })

  // ---------- Soat ----------
  let ticker = 0
  let finishTimer = 0
  function startTicking() {
    stopTicking()
    now.value = Date.now()
    ticker = window.setInterval(() => {
      now.value = Date.now()
      if (running.value && endAt.value && now.value >= endAt.value) void complete()
    }, 250)
    if (endAt.value) finishTimer = window.setTimeout(() => void complete(), Math.max(0, endAt.value - Date.now()) + 50)
  }
  function stopTicking() {
    window.clearInterval(ticker)
    window.clearTimeout(finishTimer)
  }

  // ---------- Telefonda: ilova fonda bo'lsa ham tugaganini bildirish ----------
  async function scheduleNative() {
    if (!isNative() || !endAt.value) return
    try {
      if (!(await ensurePermission())) return
      await ensureChannel()
      await cancelNative()
      const focus = mode.value === 'focus'
      await LocalNotifications.schedule({
        notifications: [
          {
            id: FOCUS_NOTIFICATION_ID,
            title: focus ? t('focus.doneFocusTitle') : t('focus.doneBreakTitle'),
            body: focus ? t('focus.doneFocusBody') : t('focus.doneBreakBody'),
            schedule: { at: new Date(endAt.value), allowWhileIdle: true },
            channelId: CHANNEL,
            extra: { kind: 'focus' },
          },
        ],
      })
    } catch {
      /* bildirishnomasiz ham taymer ishlaydi */
    }
  }
  async function cancelNative() {
    if (!isNative()) return
    try {
      await LocalNotifications.cancel({ notifications: [{ id: FOCUS_NOTIFICATION_ID }] })
    } catch {
      /* e'tiborsiz */
    }
  }

  // ---------- Boshqaruv ----------
  function start() {
    if (running.value) return
    const ms = remaining.value ?? duration.value
    if (!startedAt.value) startedAt.value = new Date().toISOString()
    endAt.value = Date.now() + ms
    remaining.value = null
    running.value = true
    persist()
    startTicking()
    void scheduleNative()
  }

  function pause() {
    if (!running.value) return
    remaining.value = left.value
    running.value = false
    endAt.value = null
    persist()
    stopTicking()
    void cancelNative()
  }

  function toggle() {
    if (running.value) pause()
    else start()
  }

  function clearRun() {
    stopTicking()
    running.value = false
    endAt.value = null
    remaining.value = null
    startedAt.value = null
    void cancelNative()
  }

  function reset() {
    clearRun()
    persist()
  }

  function setMode(m: FocusMode) {
    clearRun()
    mode.value = m
    persist()
  }

  function next(): FocusMode {
    if (mode.value !== 'focus') return 'focus'
    return cycle.value > 0 && cycle.value % settings.value.longEvery === 0 ? 'long' : 'short'
  }

  /** Tugatmasdan keyingi bosqichga o'tish (o'tkazib yuborilgan pomodoro hisoblanmaydi) */
  function skip() {
    setMode(next())
  }

  function setLink(l: FocusLink | null) {
    link.value = l
    persist()
  }

  let completing = false
  async function complete() {
    if (completing || !running.value) return
    // Boshqa tab allaqachon yakunlagan bo'lsa — uning holatini olamiz
    const disk = read<PersistedState>(STATE_KEY)
    if (disk && disk.endAt !== endAt.value) {
      adopt(disk)
      return
    }
    completing = true
    const finished = mode.value
    const began = startedAt.value ?? new Date(Date.now() - duration.value).toISOString()
    const minutes = settings.value.focus
    const linked = link.value

    if (finished === 'focus') cycle.value += 1
    const upcoming = next()
    clearRun()
    mode.value = upcoming
    const auto = finished === 'focus' ? settings.value.autoBreak : settings.value.autoFocus
    persist()
    if (auto) start()
    completing = false

    if (settings.value.sound) playDing(true)
    // Sahifa qayta ochilganda hali bosilmagan bo'lsa, brauzer tebranishni bloklaydi
    if (navigator.userActivation?.hasBeenActive ?? true) navigator.vibrate?.([200, 100, 200])
    notifyWeb(finished)

    if (finished === 'focus') {
      ui.toast(t('focus.doneFocusToast', { n: settings.value[upcoming] }))
      try {
        await api<FocusSession>('/focus/sessions', {
          method: 'POST',
          body: {
            date: todayISO(),
            started_at: began,
            minutes,
            habit_id: linked?.kind === 'habit' ? linked.id : null,
            task_id: linked?.kind === 'task' ? linked.id : null,
          },
        })
        completedTick.value++
        // Bog'langan odat — bugun uchun bajarildi deb belgilanadi
        if (linked?.kind === 'habit') {
          await api(`/habits/${linked.id}/logs/${todayISO()}`, { method: 'PUT', query: { today: todayISO() } })
          ui.toast(t('focus.habitMarked', { name: linked.label }))
          notifyDataChanged()
        }
      } catch (e) {
        ui.toast(errorMessage(e), 'error')
      }
    } else {
      ui.toast(t('focus.doneBreakToast'))
    }
  }

  /** Brauzerda sahifa ko'rinmayotgan bo'lsa (ruxsat berilgan bo'lsa) tizim xabari */
  function notifyWeb(finished: FocusMode) {
    if (isNative() || typeof Notification === 'undefined') return
    if (document.visibilityState === 'visible' || Notification.permission !== 'granted') return
    try {
      const focus = finished === 'focus'
      new Notification(focus ? t('focus.doneFocusTitle') : t('focus.doneBreakTitle'), {
        body: focus ? t('focus.doneFocusBody') : t('focus.doneBreakBody'),
        tag: 'intizom-focus',
      })
    } catch {
      /* e'tiborsiz */
    }
  }

  function adopt(s: PersistedState) {
    mode.value = s.mode
    running.value = s.running
    endAt.value = s.endAt
    remaining.value = s.remaining
    startedAt.value = s.startedAt
    cycle.value = s.cycle
    link.value = s.link
    if (running.value) startTicking()
    else stopTicking()
  }

  function updateSettings(patch: Partial<FocusSettings>) {
    const s = { ...settings.value, ...patch }
    for (const k of Object.keys(FOCUS_LIMITS) as (keyof typeof FOCUS_LIMITS)[]) s[k] = clamp(s[k], FOCUS_LIMITS[k])
    settings.value = s
  }

  // Boshqa tabdagi o'zgarishlar
  window.addEventListener('storage', (e) => {
    if (e.key === STATE_KEY && e.newValue) {
      try {
        adopt(JSON.parse(e.newValue) as PersistedState)
      } catch {
        /* e'tiborsiz */
      }
    }
    if (e.key === SETTINGS_KEY && e.newValue) {
      try {
        settings.value = { ...FOCUS_DEFAULTS, ...JSON.parse(e.newValue) }
      } catch {
        /* e'tiborsiz */
      }
    }
  })

  // Saqlangan holatdan davom etish (ilova yopiq turganda tugagan bo'lsa — yakunlanadi)
  if (running.value) startTicking()

  return {
    settings,
    mode,
    running,
    started,
    cycle,
    link,
    left,
    clock,
    progress,
    completedTick,
    durationOf,
    start,
    pause,
    toggle,
    reset,
    skip,
    setMode,
    setLink,
    updateSettings,
  }
})
