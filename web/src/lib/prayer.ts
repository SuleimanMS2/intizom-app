import type { Prayer, PrayerDay, TimeOfDay } from '@/api/types'
import { t } from '@/i18n'

export interface PrayerInfo {
  key: Prayer
  emoji: string
}

/** Nomlar tarjimada: prayer.names.*, prayer.after.* */
export const PRAYERS: PrayerInfo[] = [
  { key: 'fajr', emoji: '🌄' },
  { key: 'dhuhr', emoji: '☀️' },
  { key: 'asr', emoji: '🌤️' },
  { key: 'maghrib', emoji: '🌇' },
  { key: 'isha', emoji: '🌙' },
]

export const PRAYER_KEYS = PRAYERS.map((p) => p.key)

export const isPrayer = (v: string | null | undefined): v is Prayer =>
  !!v && (PRAYER_KEYS as string[]).includes(v)

export function prayerInfo(key: Prayer): PrayerInfo {
  return PRAYERS.find((p) => p.key === key) ?? PRAYERS[0]
}

/** Juma kuni peshin o'rniga Juma namozi */
export function prayerLabel(key: Prayer, isFriday = false): string {
  return key === 'dhuhr' && isFriday ? t('prayer.jumuah') : t(`prayer.names.${key}`)
}

export function afterLabel(key: Prayer, isFriday = false): string {
  return key === 'dhuhr' && isFriday ? t('prayer.afterJumuah') : t(`prayer.after.${key}`)
}

/** Namoz rejimi o'chiq bo'lsa, namozga bog'langan odatlar shu guruhlarga tushadi */
export const PRAYER_TO_PERIOD: Record<Prayer, TimeOfDay> = {
  fajr: 'morning',
  dhuhr: 'afternoon',
  asr: 'afternoon',
  maghrib: 'evening',
  isha: 'evening',
}

/** Namoz rejimi yoqilganda oddiy guruhlar eng yaqin namozga tushadi */
export const PERIOD_TO_PRAYER: Partial<Record<TimeOfDay, Prayer>> = {
  morning: 'fajr',
  afternoon: 'dhuhr',
  evening: 'maghrib',
}

export function toMin(hhmm: string): number {
  const [h, m] = hhmm.split(':').map(Number)
  return h * 60 + m
}

export function nowMin(d = new Date()): number {
  return d.getHours() * 60 + d.getMinutes()
}

/** Vaqt qaysi namoz bo'lagiga tushadi (bomdoddan oldingi tun — xufton bo'lagi) */
export function blockOf(hhmm: string, times: PrayerDay['times']): Prayer {
  const at = toMin(hhmm)
  let block: Prayer = 'isha'
  for (const p of PRAYER_KEYS) if (toMin(times[p]) <= at) block = p
  return block
}

/** Bo'lak tugashi: keyingi namoz vaqti (xufton uchun — yo'q) */
export function blockEnd(p: Prayer, times: PrayerDay['times']): string | null {
  const i = PRAYER_KEYS.indexOf(p)
  return i < PRAYER_KEYS.length - 1 ? times[PRAYER_KEYS[i + 1]] : null
}

export function formatDuration(mins: number): string {
  const h = Math.floor(mins / 60)
  const m = mins % 60
  const hs = h ? t('duration.h', h) : ''
  const ms = m || !h ? t('duration.m', m) : ''
  return [hs, ms].filter(Boolean).join(' ')
}

/** Keyingi namoz va unga qolgan daqiqa (xuftondan keyin — ertangi bomdod taxminan) */
export function nextPrayer(times: PrayerDay['times'], now: number): { key: Prayer; inMin: number } {
  for (const p of PRAYER_KEYS) {
    const at = toMin(times[p])
    if (at > now) return { key: p, inMin: at - now }
  }
  return { key: 'fajr', inMin: toMin(times.fajr) + 24 * 60 - now }
}

/** Hozir qaysi namoz vaqti kirgan (bomdoddan oldin — null) */
export function currentPrayer(times: PrayerDay['times'], now: number): Prayer | null {
  let cur: Prayer | null = null
  for (const p of PRAYER_KEYS) if (toMin(times[p]) <= now) cur = p
  // Bomdod vaqti quyosh chiqqach tugaydi
  if (cur === 'fajr' && now >= toMin(times.sunrise)) return null
  return cur
}

/** Rejalash uchun vaqtlar: jamoat jadvali bo'lsa jamoat vaqti, aks holda kirish vaqti */
export function planTimes(day: PrayerDay): PrayerDay['times'] {
  return day.jamoat ? { ...day.times, ...day.jamoat } : day.times
}

/** Vaqt kirishi yorlig'i: bomdodda — azon, qolgan namozlarda — kirish */
export function entryLabel(p: Prayer): string {
  return p === 'fajr' ? t('prayer.azon') : t('prayer.entry')
}
