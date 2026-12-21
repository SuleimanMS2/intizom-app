/** Ro'yxat ko'rinishidagi tarjimalar: sana nomlari, tayyor odatlar, fikrlar. */
import type { HabitColor, TimeOfDay } from '@/api/types'
import type { Locale } from './index'
import { deepCyrillic } from './translit'

/** Kirill (kr) — o'zbekcha matnlardan avtomatik o'giriladi */
function withCyrillic<T>(r: Record<Exclude<Locale, 'kr'>, T>): Record<Locale, T> {
  return { ...r, kr: deepCyrillic(r.uz) }
}

export interface DateNames {
  weekdaysShort: string[]
  weekdaysLong: string[]
  /** "18-noyabr" / "18 ноября" / "November 18" */
  day: (d: number, m: number) => string
  month: (m: number, y: number) => string
}

const UZ_MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
const RU_GEN = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
const RU_NOM = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']
const EN_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const KR_MONTHS = ['январ', 'феврал', 'март', 'апрел', 'май', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр']
const cap = (s: string) => s[0].toUpperCase() + s.slice(1)

export const DATE_NAMES: Record<Locale, DateNames> = {
  uz: {
    weekdaysShort: ['Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh', 'Ya'],
    weekdaysLong: ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba'],
    day: (d, m) => `${d}-${UZ_MONTHS[m]}`,
    month: (m, y) => `${cap(UZ_MONTHS[m])} ${y}`,
  },
  ru: {
    weekdaysShort: ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'],
    weekdaysLong: ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'],
    day: (d, m) => `${d} ${RU_GEN[m]}`,
    month: (m, y) => `${RU_NOM[m]} ${y}`,
  },
  kr: {
    weekdaysShort: ['Ду', 'Се', 'Чо', 'Па', 'Жу', 'Ша', 'Як'],
    weekdaysLong: ['Душанба', 'Сешанба', 'Чоршанба', 'Пайшанба', 'Жума', 'Шанба', 'Якшанба'],
    day: (d, m) => `${d}-${KR_MONTHS[m]}`,
    month: (m, y) => `${cap(KR_MONTHS[m])} ${y}`,
  },
  en: {
    weekdaysShort: ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'],
    weekdaysLong: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
    day: (d, m) => `${EN_MONTHS[m]} ${d}`,
    month: (m, y) => `${EN_MONTHS[m]} ${y}`,
  },
}

export interface Template {
  name: string
  icon: string
  color: HabitColor
  time_of_day: TimeOfDay
  cue: string
  two_minute: string
}

type TemplateText = [name: string, cue: string, two: string]
const TEMPLATE_BASE: { icon: string; color: HabitColor; time_of_day: TimeOfDay }[] = [
  { icon: '💧', color: 'sky', time_of_day: 'morning' },
  { icon: '📚', color: 'lavender', time_of_day: 'evening' },
  { icon: '💪', color: 'peach', time_of_day: 'morning' },
  { icon: '🧘', color: 'teal', time_of_day: 'morning' },
  { icon: '🚶', color: 'sage', time_of_day: 'afternoon' },
  { icon: '✍️', color: 'sand', time_of_day: 'evening' },
  { icon: '📵', color: 'rose', time_of_day: 'evening' },
  { icon: '🗣️', color: 'sky', time_of_day: 'anytime' },
]
const TEMPLATE_TEXT = withCyrillic<TemplateText[]>({
  uz: [
    ['Suv ichish', "Uyg'onganimdan keyin, oshxonada", '1 stakan suv ichish'],
    ["Kitob o'qish", 'Uxlashdan oldin, karavotda', "1 bet o'qish"],
    ['Badantarbiya', 'Tishimni yuvgandan keyin', "5 marta o'tirib-turish"],
    ['Meditatsiya', 'Ertalabki choydan oldin', '1 daqiqa chuqur nafas olish'],
    ['Piyoda yurish', 'Tushlikdan keyin', 'Uy atrofida bir aylanish'],
    ['Kundalik yozish', 'Kechki ovqatdan keyin', 'Bitta jumla yozish'],
    ['Telefonsiz kech', 'Soat 22:00 da', "Telefonni boshqa xonaga qo'yish"],
    ['Ingliz tili', "Ishga ketayotganda, yo'lda", "5 ta yangi so'z"],
  ],
  ru: [
    ['Пить воду', 'После пробуждения, на кухне', 'Выпить 1 стакан воды'],
    ['Читать книгу', 'Перед сном, в кровати', 'Прочитать 1 страницу'],
    ['Зарядка', 'После чистки зубов', '5 приседаний'],
    ['Медитация', 'Перед утренним чаем', '1 минута глубокого дыхания'],
    ['Прогулка', 'После обеда', 'Один круг вокруг дома'],
    ['Дневник', 'После ужина', 'Написать одно предложение'],
    ['Вечер без телефона', 'В 22:00', 'Убрать телефон в другую комнату'],
    ['Английский язык', 'По дороге на работу', '5 новых слов'],
  ],
  en: [
    ['Drink water', 'After waking up, in the kitchen', 'Drink 1 glass of water'],
    ['Read a book', 'Before bed, in bed', 'Read 1 page'],
    ['Exercise', 'After brushing my teeth', '5 squats'],
    ['Meditation', 'Before morning tea', '1 minute of deep breathing'],
    ['Walk', 'After lunch', 'One lap around the house'],
    ['Journal', 'After dinner', 'Write one sentence'],
    ['Phone-free evening', 'At 10 PM', 'Put the phone in another room'],
    ['Learn English', 'On the way to work', '5 new words'],
  ],
})

export function templatesFor(l: Locale): Template[] {
  return TEMPLATE_BASE.map((b, i) => {
    const [name, cue, two_minute] = TEMPLATE_TEXT[l][i]
    return { ...b, name, cue, two_minute }
  })
}

/** Atom odatlar g'oyalaridan ilhomlangan qisqa fikrlar */
export const TIPS = withCyrillic<string[]>({
  uz: [
    "Kichik qadamlar ham katta yo'lning bir qismi.",
    'Bugun 1% yaxshiroq — bir yilda butunlay boshqa odam.',
    'Motivatsiya kelib-ketadi, tizim esa qoladi.',
    'Mukammallik emas, davomiylik muhim.',
    "Bir kun o'tkazib yuborish mumkin, ikki kun — yo'q.",
    "Har bir bajarilgan odat — kim bo'lishni xohlashingga berilgan ovoz.",
    "Ko'rinadigan qil, oson qil, yoqimli qil.",
    'Boshlash uchun 2 daqiqa yetarli.',
  ],
  ru: [
    'Маленькие шаги — тоже часть большого пути.',
    'Сегодня на 1% лучше — через год совсем другой человек.',
    'Мотивация приходит и уходит, а система остаётся.',
    'Важно не совершенство, а постоянство.',
    'Пропустить один день можно, два — нельзя.',
    'Каждая выполненная привычка — голос за того, кем вы хотите стать.',
    'Сделайте очевидным, лёгким и приятным.',
    'Чтобы начать, достаточно 2 минут.',
  ],
  en: [
    'Small steps are part of a long road too.',
    '1% better today — a different person in a year.',
    'Motivation comes and goes; systems stay.',
    'Consistency matters more than perfection.',
    'Missing one day is fine; never miss twice.',
    'Every habit you complete is a vote for who you want to become.',
    'Make it obvious, make it easy, make it satisfying.',
    'Two minutes is enough to begin.',
  ],
})

export const IDENTITY_EXAMPLES = withCyrillic<string[]>({
  uz: ["har kuni o'qiydigan odamman", "sog'lig'iga g'amxo'rlik qiladigan odamman", "va'dasining ustidan chiqadigan odamman"],
  ru: ['человек, который читает каждый день', 'человек, который заботится о своём здоровье', 'человек, который держит слово'],
  en: ['a person who reads every day', 'a person who cares for their health', 'a person who keeps their word'],
})

export type NoteTemplateKey = 'blank' | 'shopping' | 'meds' | 'todo' | 'ideas'

/** Qoralama shablonlari: sarlavha har tilda */
export const NOTE_TEMPLATE_TITLES = withCyrillic<Record<NoteTemplateKey, string>>({
  uz: { blank: '', shopping: "🛒 Bozor ro'yxati", meds: '💊 Dorilar', todo: '✅ Qilinadigan ishlar', ideas: "💡 G'oyalar" },
  ru: { blank: '', shopping: '🛒 Список покупок', meds: '💊 Лекарства', todo: '✅ Список дел', ideas: '💡 Идеи' },
  en: { blank: '', shopping: '🛒 Shopping list', meds: '💊 Medicines', todo: '✅ To-do', ideas: '💡 Ideas' },
})
