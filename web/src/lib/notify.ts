/**
 * Lokal bildirishnomalar (1-bosqich): telefonning o'zida rejalashtiriladi,
 * server va Firebase kerak emas. Ilova ochilganda va har bir o'zgarishdan keyin
 * keyingi kunlar uchun qayta rejalashtiriladi.
 */
import { Capacitor } from '@capacitor/core'
import { LocalNotifications, type LocalNotificationSchema } from '@capacitor/local-notifications'
import { api } from '@/api/client'
import type { Prayer, TimeOfDay } from '@/api/types'
import { t } from '@/i18n'
import { todayISO } from './date'
import { showBanner } from './reminderBus'
import { afterLabel, isPrayer, PERIOD_TO_PRAYER, prayerInfo, prayerLabel, PRAYER_KEYS, PRAYER_TO_PERIOD, toMin } from './prayer'

// ---------- Sozlamalar (shu qurilmada saqlanadi) ----------

export interface NotifySettings {
  enabled: boolean
  prayers: boolean
  prayerBefore: number // daqiqa
  habits: boolean
  tasks: boolean
}

const KEY = 'intizom-notify'
const DEFAULTS: NotifySettings = { enabled: false, prayers: true, prayerBefore: 10, habits: true, tasks: true }

export function getNotifySettings(): NotifySettings {
  try {
    return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) || '{}') }
  } catch {
    return { ...DEFAULTS }
  }
}

export function saveNotifySettings(s: NotifySettings) {
  try {
    localStorage.setItem(KEY, JSON.stringify(s))
  } catch {
    /* e'tiborsiz */
  }
}

export const isNative = () => Capacitor.isNativePlatform()
const isIOS = () => Capacitor.getPlatform() === 'ios'
/** Web: brauzerning Notification API'si (sahifa ochiq turganida ishlaydi) */
export const webSupported = () => !isNative() && typeof window !== 'undefined' && 'Notification' in window
/** Shu qurilmada eslatmalar ishlay oladimi */
export const notifySupported = () => isNative() || webSupported()

// ---------- Ruxsatlar ----------

export async function ensurePermission(): Promise<boolean> {
  if (webSupported()) {
    if (Notification.permission === 'default') await Notification.requestPermission()
    return Notification.permission === 'granted'
  }
  if (!isNative()) return false
  let p = await LocalNotifications.checkPermissions()
  if (p.display === 'prompt' || p.display === 'prompt-with-rationale') p = await LocalNotifications.requestPermissions()
  return p.display === 'granted'
}

/** Android 12+: eslatma aniq daqiqasida kelishi uchun ("Alarms & reminders") */
export async function exactAlarmGranted(): Promise<boolean> {
  if (!isNative() || isIOS()) return true
  try {
    return (await LocalNotifications.checkExactNotificationSetting()).exact_alarm === 'granted'
  } catch {
    return true
  }
}

export async function openExactAlarmSetting() {
  if (!isNative() || isIOS()) return
  try {
    await LocalNotifications.changeExactNotificationSetting()
  } catch {
    /* eski Android — kerak emas */
  }
}

export const CHANNEL = 'intizom-reminders'
/** Fokus taymeri tugashi haqidagi eslatma — umumiy qayta rejalashtirishda o'chirilmaydi */
export const FOCUS_NOTIFICATION_ID = 777_777
let channelReady = false
export async function ensureChannel() {
  if (channelReady || isIOS()) return
  await LocalNotifications.createChannel({
    id: CHANNEL,
    name: 'Intizom',
    description: t('notify.channel'),
    importance: 4,
    visibility: 1,
    vibration: true,
  })
  channelReady = true
}

// ---------- Ma'lumot ----------

interface ReminderDay {
  date: string
  is_friday: boolean
  prayer: { times: Record<string, string>; jamoat: Record<string, string> | null } | null
  habits: { id: number; name: string; icon: string; time_of_day: TimeOfDay }[]
  tasks: { id: number; title: string; time: string | null; slot: Prayer | null }[]
}

/** Namoz rejimi o'chiq bo'lsa, kun qismlari bo'yicha eslatma vaqtlari */
const PERIOD_AT: Record<string, number> = { morning: 7 * 60 + 30, afternoon: 13 * 60, evening: 20 * 60, anytime: 20 * 60 }
const PERIOD_EMOJI: Record<string, string> = { morning: '🌅', afternoon: '☀️', evening: '🌙', anytime: '✨' }
const AFTER_PRAYER = 20 // namozdan keyin necha daqiqada

/** Mahalliy vaqt: sana + kun boshidan daqiqa */
const at = (iso: string, minutes: number) => {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d, Math.floor(minutes / 60), minutes % 60, 0, 0)
}

/** Barqaror butun son ID (bir xil eslatma qayta rejalashtirilsa ID o'zgarmaydi) */
function idOf(key: string): number {
  let h = 2166136261
  for (let i = 0; i < key.length; i++) h = Math.imul(h ^ key.charCodeAt(i), 16777619)
  return (h >>> 1) % 2_000_000_000 || 1
}

const list = (items: string[], max = 4) =>
  items.length > max ? `${items.slice(0, max).join(' · ')} · +${items.length - max}` : items.join(' · ')

/** Bildirishnomadagi harakatlar uchun ma'lumot (banner "✓ Bajarildi" tugmalari) */
export interface ReminderExtra {
  kind: 'prayer' | 'group' | 'task' | 'test' | 'focus'
  date?: string
  prayer?: Prayer
  taskId?: number
  items?: { type: 'habit' | 'task'; id: number; label: string }[]
}

export function buildNotifications(days: ReminderDay[], s: NotifySettings, now = new Date()): LocalNotificationSchema[] {
  const out: LocalNotificationSchema[] = []
  const push = (key: string, when: Date, title: string, body: string, extra: ReminderExtra) => {
    if (when.getTime() <= now.getTime() + 30_000) return
    out.push({
      id: idOf(key),
      title,
      body,
      schedule: { at: when, allowWhileIdle: true },
      channelId: CHANNEL,
      extra,
    })
  }

  for (const day of days) {
    const plan = day.prayer ? { ...day.prayer.times, ...(day.prayer.jamoat ?? {}) } : null

    // Namozlar
    if (s.prayers && plan) {
      for (const p of PRAYER_KEYS) {
        const name = prayerLabel(p, day.is_friday)
        const time = plan[p]
        const title = `${prayerInfo(p).emoji} ${name} · ${time}`
        const body = s.prayerBefore
          ? t(day.prayer!.jamoat ? 'notify.jamoatSoon' : 'notify.prayerSoon', { name, m: s.prayerBefore })
          : t(day.prayer!.jamoat ? 'notify.jamoatNow' : 'notify.prayerNow', { name })
        push(`p:${day.date}:${p}`, at(day.date, toMin(time) - s.prayerBefore), title, body, {
          kind: 'prayer',
          date: day.date,
          prayer: p,
        })
      }
    }

    // Odatlar va bo'lakka bog'langan vazifalar — bitta guruh eslatmasi
    type Item = NonNullable<ReminderExtra['items']>[number]
    const groups = new Map<string, { minutes: number; title: string; items: Item[] }>()
    const addTo = (key: string, item: Item) => {
      if (!groups.has(key)) {
        if (plan && isPrayer(key)) {
          groups.set(key, {
            minutes: toMin(plan[key]) + AFTER_PRAYER,
            title: `${prayerInfo(key).emoji} ${afterLabel(key, day.is_friday)}`,
            items: [],
          })
        } else {
          const label = key === 'anytime' ? t('notify.todayHabits') : t(`time.${key}`)
          groups.set(key, { minutes: PERIOD_AT[key], title: `${PERIOD_EMOJI[key]} ${label}`, items: [] })
        }
      }
      groups.get(key)!.items.push(item)
    }
    const anchor = (tod: TimeOfDay): string => {
      if (plan) return isPrayer(tod) ? tod : (PERIOD_TO_PRAYER[tod] ?? 'anytime')
      return isPrayer(tod) ? PRAYER_TO_PERIOD[tod] : tod
    }
    if (s.habits) for (const h of day.habits) addTo(anchor(h.time_of_day), { type: 'habit', id: h.id, label: `${h.icon} ${h.name}` })
    if (s.tasks) {
      for (const task of day.tasks) {
        if (task.time) {
          push(`t:${day.date}:${task.id}`, at(day.date, toMin(task.time)), `📝 ${task.title}`, t('notify.taskNow', { time: task.time }), {
            kind: 'task',
            date: day.date,
            taskId: task.id,
          })
        } else if (task.slot) {
          addTo(anchor(task.slot), { type: 'task', id: task.id, label: `📝 ${task.title}` })
        }
      }
    }
    for (const [key, g] of groups) {
      push(`g:${day.date}:${key}`, at(day.date, g.minutes), g.title, list(g.items.map((i) => i.label)), {
        kind: 'group',
        date: day.date,
        items: g.items,
      })
    }
  }

  out.sort((a, b) => (a.schedule!.at as Date).getTime() - (b.schedule!.at as Date).getTime())
  // iOS bir vaqtda ko'pi bilan 64 ta eslatma saqlaydi
  return isIOS() ? out.slice(0, 60) : out
}

// ---------- Web: sahifa ochiq turganida taymerlar bilan ----------

let webTimers: number[] = []
let onWebClick: (() => void) | null = null
/** Web bildirishnoma bosilganda (masalan, "Bugun" sahifasiga o'tish) */
export function setWebClickHandler(fn: () => void) {
  onWebClick = fn
}

function showWeb(title: string, body: string, tag: string) {
  if (!webSupported() || Notification.permission !== 'granted') return
  const n = new Notification(title, { body, tag, icon: '/favicon.svg' })
  n.onclick = () => {
    window.focus()
    onWebClick?.()
    n.close()
  }
}

/** Sahifa ko'rinib turgan va faol bo'lsa — sayt ichida banner, aks holda tizim bildirishnomasi */
function deliverWeb(title: string, body: string, tag: string, extra: ReminderExtra) {
  if (document.visibilityState === 'visible' && document.hasFocus()) showBanner(title, body, extra)
  else showWeb(title, body, tag)
}

function clearWebTimers() {
  webTimers.forEach((id) => window.clearTimeout(id))
  webTimers = []
}

async function rescheduleWeb(): Promise<number> {
  clearWebTimers()
  const s = getNotifySettings()
  if (!s.enabled || Notification.permission !== 'granted') return 0
  // Bugun va ertaga; soatlik yangilanish keyingi kunlarni o'zi qo'shib boradi
  const days = await api<ReminderDay[]>('/reminders', { query: { start: todayISO(), days: 2 } })
  const items = buildNotifications(days, s)
  for (const n of items) {
    const delay = (n.schedule!.at as Date).getTime() - Date.now()
    webTimers.push(window.setTimeout(() => deliverWeb(n.title, n.body, String(n.id), n.extra as ReminderExtra), delay))
  }
  return items.length
}

// ---------- Rejalashtirish ----------

let running: Promise<number> | null = null
let timer = 0
/** Admin sozlamasi (features.notifications); o'chiq bo'lsa hech narsa rejalashtirilmaydi */
let featureOn = false

export function setNotifyFeature(on: boolean) {
  featureOn = on
}

/** Barcha eslatmalarni qaytadan rejalashtiradi; nechta rejalashtirilganini qaytaradi */
export async function rescheduleAll(): Promise<number> {
  if (!notifySupported()) return 0
  if (running) return running
  running = (async () => {
    try {
      if (webSupported()) {
        if (!featureOn) {
          clearWebTimers()
          return 0
        }
        return await rescheduleWeb()
      }
      const pending = await LocalNotifications.getPending()
      const stale = pending.notifications.filter((n) => n.id !== FOCUS_NOTIFICATION_ID)
      if (stale.length) {
        await LocalNotifications.cancel({ notifications: stale.map((n) => ({ id: n.id })) })
      }
      const s = getNotifySettings()
      if (!featureOn || !s.enabled) return 0
      if ((await LocalNotifications.checkPermissions()).display !== 'granted') return 0
      await ensureChannel()
      const days = await api<ReminderDay[]>('/reminders', { query: { start: todayISO(), days: isIOS() ? 3 : 7 } })
      const items = buildNotifications(days, s)
      if (items.length) await LocalNotifications.schedule({ notifications: items })
      return items.length
    } catch {
      return 0
    } finally {
      running = null
    }
  })()
  return running
}

/** O'zgarishlardan keyin (odat belgilandi, vazifa qo'shildi...) — bir necha soniyadan so'ng */
export function scheduleSoon(delay = 2500) {
  if (!notifySupported()) return
  window.clearTimeout(timer)
  timer = window.setTimeout(() => void rescheduleAll(), delay)
}

export async function sendTest(): Promise<boolean> {
  if (!(await ensurePermission())) return false
  if (webSupported()) {
    window.setTimeout(() => deliverWeb(t('notify.testTitle'), t('notify.testBody'), 'intizom-test', { kind: 'test' }), 5000)
    return true
  }
  await ensureChannel()
  await LocalNotifications.schedule({
    notifications: [
      {
        id: 999_999,
        title: t('notify.testTitle'),
        body: t('notify.testBody'),
        schedule: { at: new Date(Date.now() + 5000), allowWhileIdle: true },
        channelId: CHANNEL,
        extra: { kind: 'test' } satisfies ReminderExtra,
      },
    ],
  })
  return true
}
