import type { HabitColor, TimeOfDay } from '@/api/types'
import { locale, t } from '@/i18n'
import { templatesFor, TIPS, type Template } from '@/i18n/content'
import { afterLabel, isPrayer, prayerInfo } from './prayer'

/** Yumshoq, past to'yinganlikdagi ranglar — ko'zni charchatmaydi */
export const HABIT_COLORS: Record<HabitColor, string> = {
  sage: '#6fa58b',
  teal: '#5aa6a2',
  sky: '#6e9fc4',
  lavender: '#9c8cc8',
  rose: '#d2879a',
  peach: '#e39a72',
  sand: '#c9a85e',
}
export const COLOR_KEYS = Object.keys(HABIT_COLORS) as HabitColor[]

export const colorName = (c: HabitColor) => t(`colors.${c}`)

const PERIODS: { key: TimeOfDay; emoji: string }[] = [
  { key: 'morning', emoji: '🌅' },
  { key: 'afternoon', emoji: '☀️' },
  { key: 'evening', emoji: '🌙' },
  { key: 'anytime', emoji: '✨' },
]

/** Kun qismlari (joriy tilda) */
export function timeOfDay(): { key: TimeOfDay; label: string; emoji: string }[] {
  return PERIODS.map((p) => ({ ...p, label: t(`time.${p.key}`) }))
}

export const EMOJIS = [
  '💧', '📚', '🏃', '🧘', '💪', '🥗', '😴', '✍️', '🎯', '🧠', '🚶', '🤲',
  '🎸', '💊', '🌿', '🍎', '📵', '🧹', '💰', '🗣️', '🦷', '🌅', '📝', '❤️',
  '🚴', '🏊', '☀️', '🙂', '🎨', '💻', '🧴', '🫖',
]

export type { Template }
export const templates = (): Template[] => templatesFor(locale())
export const tips = (): string[] => TIPS[locale()]

export function colorOf(c: HabitColor | string): string {
  return HABIT_COLORS[c as HabitColor] ?? HABIT_COLORS.sage
}

/** Odat vaqti yorlig'i: "🌅 Ertalab" yoki "🌄 Bomdoddan keyin" */
export function timeLabel(key: TimeOfDay): { emoji: string; label: string } {
  if (isPrayer(key)) return { emoji: prayerInfo(key).emoji, label: afterLabel(key) }
  const p = PERIODS.find((x) => x.key === key) ?? PERIODS[3]
  return { emoji: p.emoji, label: t(`time.${p.key}`) }
}
