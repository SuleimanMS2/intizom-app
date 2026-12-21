import type { JSONContent } from '@tiptap/vue-3'
import type { NoteColor, NoteFont, NoteSize } from '@/api/types'
import { formatDay, toISO, todayISO } from './date'
import { HABIT_COLORS } from './habits'

export const NOTE_COLORS: NoteColor[] = ['default', 'sage', 'teal', 'sky', 'lavender', 'rose', 'peach', 'sand']

/** Qayd foni uchun --c qiymati (rangsiz — null) */
export function noteTint(c: NoteColor): string | null {
  return c === 'default' ? null : HABIT_COLORS[c]
}

export const FONT_STACKS: Record<NoteFont, string> = {
  sans: "'Manrope Variable', ui-sans-serif, system-ui, sans-serif",
  serif: "Georgia, 'Iowan Old Style', 'Times New Roman', serif",
  mono: "ui-monospace, 'Cascadia Code', 'SFMono-Regular', Consolas, monospace",
}

export const FONT_SIZES: Record<NoteSize, string> = { sm: '15px', md: '17px', lg: '20px' }

/** Matn uchun ranglar — yorug' va qorong'i mavzuda ham o'qiladigan o'rta tonlar */
export const TEXT_COLORS = ['#c25b4e', '#c47a2c', '#3f8a5f', '#3d77a8', '#7a62b0', '#b0577a', '#6b7571']

/** Fon (marker) ranglari — yarim shaffof, ikkala mavzuda ham yumshoq */
export const HIGHLIGHTS = [
  'rgba(250, 204, 21, 0.38)',
  'rgba(74, 222, 128, 0.32)',
  'rgba(96, 165, 250, 0.32)',
  'rgba(244, 114, 182, 0.3)',
  'rgba(251, 146, 60, 0.32)',
]

export const EMPTY_DOC: JSONContent = { type: 'doc', content: [{ type: 'paragraph' }] }

export function checklistDoc(items: string[] = ['']): JSONContent {
  return {
    type: 'doc',
    content: [
      {
        type: 'taskList',
        content: items.map((text) => ({
          type: 'taskItem',
          attrs: { checked: false },
          content: [{ type: 'paragraph', content: text ? [{ type: 'text', text }] : undefined }],
        })),
      },
    ],
  }
}

export function bulletDoc(): JSONContent {
  return {
    type: 'doc',
    content: [{ type: 'bulletList', content: [{ type: 'listItem', content: [{ type: 'paragraph' }] }] }],
  }
}

export function parseDoc(raw: string): JSONContent {
  if (!raw) return EMPTY_DOC
  try {
    const doc = JSON.parse(raw) as JSONContent
    return doc && doc.type === 'doc' ? doc : EMPTY_DOC
  } catch {
    return EMPTY_DOC
  }
}

/** Ro'yxat bandlari: jami va belgilanganlari */
export function countChecks(doc: JSONContent): { total: number; done: number } {
  let total = 0
  let done = 0
  const walk = (n: JSONContent) => {
    if (n.type === 'taskItem') {
      total++
      if (n.attrs?.checked) done++
    }
    n.content?.forEach(walk)
  }
  walk(doc)
  return { total, done }
}

/** Kartadagi sana: bugun bo'lsa soat, aks holda kun */
export function formatUpdated(iso: string): string {
  const d = new Date(iso)
  if (toISO(d) === todayISO()) return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  return formatDay(toISO(d))
}
