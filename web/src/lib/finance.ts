import type { FinanceCategory } from '@/api/types'
import { t } from '@/i18n'
import { addDays, addMonths, formatDay, fromISO, monthTitle, relativeLabel, startOfMonth, startOfWeek, todayISO } from './date'

export type Period = 'day' | 'week' | 'month'
export const PERIODS: Period[] = ['day', 'week', 'month']

/** 1 500 000 — bo'shliq bilan guruhlangan */
export function fmtMoney(n: number): string {
  const sign = n < 0 ? '−' : ''
  return (
    sign +
    Math.abs(Math.round(n))
      .toString()
      .replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
  )
}

/** Diagramma o'qlari uchun qisqa: 150 ming, 1,5 mln */
export function fmtShort(n: number): string {
  const a = Math.abs(n)
  const one = (v: number) => (v >= 10 ? Math.round(v).toString() : (Math.round(v * 10) / 10).toString().replace('.', ','))
  if (a >= 1e9) return `${one(a / 1e9)} ${t('finance.units.b')}`
  if (a >= 1e6) return `${one(a / 1e6)} ${t('finance.units.m')}`
  if (a >= 1e3) return `${one(a / 1e3)} ${t('finance.units.k')}`
  return String(Math.round(a))
}

/** Matndan faqat raqamlar (kiritishda "1 500 000" → 1500000) */
export function parseAmount(s: string): number {
  const digits = s.replace(/\D/g, '').slice(0, 12)
  return digits ? Number(digits) : 0
}

export function categoryName(c: FinanceCategory | undefined | null): string {
  if (!c) return t('finance.noCategory')
  return c.key ? t(`finance.cat.${c.key}`) : c.name
}

/** Tanlangan davr: [boshlanish, tugash] (ikkalasi ham kiradi) */
export function periodRange(period: Period, anchor: string): [string, string] {
  if (period === 'day') return [anchor, anchor]
  if (period === 'week') {
    const s = startOfWeek(anchor)
    return [s, addDays(s, 6)]
  }
  const s = startOfMonth(anchor)
  return [s, addDays(addMonths(s, 1), -1)]
}

export function shiftAnchor(period: Period, anchor: string, dir: 1 | -1): string {
  if (period === 'day') return addDays(anchor, dir)
  if (period === 'week') return addDays(startOfWeek(anchor), dir * 7)
  return addMonths(anchor, dir)
}

export function periodTitle(period: Period, anchor: string): string {
  if (period === 'day') return relativeLabel(anchor, todayISO())
  if (period === 'month') return monthTitle(anchor)
  const [s, e] = periodRange('week', anchor)
  const a = fromISO(s)
  const b = fromISO(e)
  // Bir oy ichida: "23–29 noyabr", aks holda "30 noyabr – 6 dekabr"
  if (a.getMonth() === b.getMonth()) return `${a.getDate()}–${formatDay(e)}`
  return `${formatDay(s)} – ${formatDay(e)}`
}

export function isCurrent(period: Period, anchor: string): boolean {
  const [s, e] = periodRange(period, todayISO())
  return anchor >= s && anchor <= e
}
