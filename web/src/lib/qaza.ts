import type { QazaPlan, QazaPrayer } from '@/api/types'

export const QAZA_PRAYERS: QazaPrayer[] = ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha', 'witr']

/** Kun osmoni: tongdan tungacha — qatorlar chetida bitta uzluksiz gradient bo'lib ko'rinadi */
export const SKY: Record<QazaPrayer, string> = {
  fajr: '#f0b48c',
  dhuhr: '#e9c868',
  asr: '#dc9a5e',
  maghrib: '#c9716e',
  isha: '#6a71ad',
  witr: '#434b86',
}

const AVG_MONTH_DAYS = 365.2425 / 12

/** Backend bilan bir xil formula (oldindan ko'rsatish uchun) */
export function qazaDays(p: Pick<QazaPlan, 'puberty_year' | 'puberty_month' | 'regular_year' | 'regular_month' | 'haid_days' | 'nifas_days'>, today = new Date()): number {
  if (!p.puberty_year || !p.regular_year) return 0
  const start = Date.UTC(p.puberty_year, (p.puberty_month ?? 1) - 1, 1)
  let end = p.regular_month ? Date.UTC(p.regular_year, p.regular_month - 1, 1) : Date.UTC(p.regular_year + 1, 0, 1)
  end = Math.min(end, Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()))
  const days = Math.max(0, Math.round((end - start) / 86_400_000))
  const excused = Math.round((days / AVG_MONTH_DAYS) * p.haid_days) + p.nifas_days
  return Math.max(0, days - excused)
}

/** 12 345 — bo'sh joy bilan guruhlash (barcha tillarda o'qilishi oson) */
export function groupNum(n: number): string {
  return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
}
