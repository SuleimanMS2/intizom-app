import { createI18n } from 'vue-i18n'
import enBase from './en'
import { LANDING } from './landing'
import ruBase from './ru'
import uzBase from './uz'
import { deepCyrillic } from './translit'

// Landing sahifa matnlari alohida faylda
const uz = { ...uzBase, landing: LANDING.uz }
const ru = { ...ruBase, landing: LANDING.ru }
const en = { ...enBase, landing: LANDING.en }

/** O'zbek kirill: alohida fayl yo'q, uz.ts dan avtomatik o'giriladi */
const kr = deepCyrillic(uz)

/** kr — o'zbek kirill (HTML lang va Accept-Language da: uz-Cyrl) */
export type Locale = 'uz' | 'kr' | 'ru' | 'en'

export const LOCALES: { key: Locale; label: string; short: string }[] = [
  { key: 'uz', label: "O'zbekcha", short: 'UZ' },
  { key: 'kr', label: 'Ўзбекча', short: 'ЎЗ' },
  { key: 'ru', label: 'Русский', short: 'RU' },
  { key: 'en', label: 'English', short: 'EN' },
]

const STORAGE_KEY = 'intizom-lang'

function initialLocale(): Locale {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (LOCALES.some((l) => l.key === saved)) return saved as Locale
  } catch {
    /* saqlangan til yo'q */
  }
  // Standart — o'zbekcha (tizim tili rus bo'lsa ham); foydalanuvchi profilda yoki kirish sahifasida almashtiradi
  return 'uz'
}

/** Rus tilida ko'plik shakllari: 1 день, 2 дня, 5 дней */
function ruPlural(n: number): number {
  const m10 = n % 10
  const m100 = n % 100
  if (m10 === 1 && m100 !== 11) return 0
  if (m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20)) return 1
  return 2
}

export const i18n = createI18n({
  legacy: false,
  locale: initialLocale(),
  fallbackLocale: { kr: ['uz'], default: ['uz'] },
  messages: { uz, kr, ru, en },
  pluralRules: { ru: ruPlural },
  missingWarn: false,
  fallbackWarn: false,
})

/** Komponentdan tashqarida (lib/*) ishlatish uchun; til almashsa reaktiv yangilanadi */
export const t = i18n.global.t

export function locale(): Locale {
  return i18n.global.locale.value as Locale
}

/** BCP 47 kodi: HTML lang va Accept-Language uchun */
export function langTag(l: Locale = locale()): string {
  return l === 'kr' ? 'uz-Cyrl' : l
}

export function setLocale(l: Locale) {
  i18n.global.locale.value = l
  document.documentElement.lang = langTag(l)
  try {
    localStorage.setItem(STORAGE_KEY, l)
  } catch {
    /* e'tiborsiz */
  }
}

document.documentElement.lang = langTag()
