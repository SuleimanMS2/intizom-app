import { locale, t } from '@/i18n'
import { DATE_NAMES } from '@/i18n/content'

const names = () => DATE_NAMES[locale()]
export const weekdaysShort = () => names().weekdaysShort
export const weekdaysLong = () => names().weekdaysLong

const pad = (n: number) => String(n).padStart(2, '0')

/** Mahalliy vaqt bo'yicha YYYY-MM-DD */
export function toISO(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export function fromISO(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export const todayISO = () => toISO(new Date())

export function addDays(iso: string, n: number): string {
  const d = fromISO(iso)
  d.setDate(d.getDate() + n)
  return toISO(d)
}

/** 0 = dushanba ... 6 = yakshanba */
export function weekdayIndex(iso: string): number {
  return (fromISO(iso).getDay() + 6) % 7
}

export function startOfWeek(iso: string): string {
  return addDays(iso, -weekdayIndex(iso))
}

export function startOfMonth(iso: string): string {
  return `${iso.slice(0, 7)}-01`
}

export function addMonths(iso: string, n: number): string {
  const d = fromISO(startOfMonth(iso))
  d.setMonth(d.getMonth() + n)
  return toISO(d)
}

export function formatDay(iso: string): string {
  const d = fromISO(iso)
  return names().day(d.getDate(), d.getMonth())
}

export function formatLong(iso: string): string {
  return `${weekdaysLong()[weekdayIndex(iso)]}, ${formatDay(iso)}`
}

export function monthTitle(iso: string): string {
  const d = fromISO(iso)
  return names().month(d.getMonth(), d.getFullYear())
}

export function relativeLabel(iso: string, today: string): string {
  if (iso === today) return t('common.today')
  if (iso === addDays(today, 1)) return t('common.tomorrow')
  if (iso === addDays(today, -1)) return t('common.yesterday')
  return formatLong(iso)
}

export function greeting(now = new Date()): string {
  const h = now.getHours()
  if (h >= 5 && h < 11) return t('greet.morning')
  if (h >= 11 && h < 17) return t('greet.day')
  if (h >= 17 && h < 22) return t('greet.evening')
  return t('greet.night')
}

export function daysLabel(days: number[]): string {
  if (days.length === 7) return t('days.everyday')
  const key = [...days].sort().join('')
  if (key === '01234') return t('days.workdays')
  if (key === '56') return t('days.weekend')
  return days.map((d) => weekdaysShort()[d]).join(', ')
}
