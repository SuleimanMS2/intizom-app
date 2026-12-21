/**
 * O'zbek lotin yozuvidan kirill yozuviga avtomatik o'girish.
 *
 * Kirill tarjimasi alohida fayl sifatida yozilmaydi: uz.ts va content.ts dagi matnlar
 * shu funksiya orqali o'giriladi, shuning uchun yangi matn qo'shilganda kirillcha ham o'zi paydo bo'ladi.
 * Qoidaga to'g'ri kelmaydigan so'zlar EXCEPTIONS ga qo'shiladi.
 * Backenddagi nusxasi: backend/app/translit.py — qoidalarni o'zgartirsangiz, ikkalasini ham yangilang.
 */

const APOS = "'’‘ʻʼ`"
const isApos = (c: string | undefined) => !!c && APOS.includes(c)
const isLetter = (c: string | undefined) => !!c && /[A-Za-z]/.test(c)
const VOWELS = 'aeiou'

const SINGLE: Record<string, string> = {
  a: 'а', b: 'б', c: 'ц', d: 'д', f: 'ф', g: 'г', h: 'ҳ', i: 'и', j: 'ж', k: 'к', l: 'л', m: 'м',
  n: 'н', o: 'о', p: 'п', q: 'қ', r: 'р', s: 'с', t: 'т', u: 'у', v: 'в', w: 'в', x: 'х', y: 'й', z: 'з',
}

/**
 * Qoidaga bo'ysunmaydigan so'z o'zaklari (kichik harfda). Qo'shimchalar bilan ham ishlaydi:
 * "kompyuterdagi" → "компьютердаги", "firewall'ini" → "файрволини".
 */
const EXCEPTIONS: [stem: string, cyr: string][] = [
  ['sentabr', 'сентябр'],
  ['oktabr', 'октябр'],
  ['kompyuter', 'компьютер'],
  ['backend', 'бэкенд'],
  ['firewall', 'файрвол'],
  ['rayon', 'район'],
]

/** Yolg'iz turgan qisqartmalar (hafta kunlari: Du · Ch · Ju) */
const WHOLE: Record<string, string> = { ch: 'чо', sh: 'ша', ya: 'як' }

/** Lotincha qoladigan so'zlar: brendlar, texnik atamalar, domenlar */
const KEEP = new Set(['email', 'ios', 'android', 'apk', 'google', 'telegram', 'pwa', 'id', 'url', 'http', 'https', 'example', 'com', 'gmail', 'ok'])

function applyCase(src: string, out: string): string {
  if (src.length > 1 && src === src.toUpperCase() && src !== src.toLowerCase()) return out.toUpperCase()
  if (src[0] !== src[0].toLowerCase()) return out[0].toUpperCase() + out.slice(1)
  return out
}

function word(w: string, after = ''): string {
  const lower = w.toLowerCase()
  if (!after) {
    if (KEEP.has(lower)) return w
    if (WHOLE[lower]) return applyCase(w, WHOLE[lower])
    const ex = EXCEPTIONS.find(([stem]) => lower.startsWith(stem))
    if (ex) {
      const rest = w.slice(ex[0].length).replace(/^['’‘ʻʼ`]/, '')
      return applyCase(w.slice(0, ex[0].length), ex[1]) + (rest ? word(rest, ex[0].slice(-1)) : '')
    }
  }

  let out = ''
  for (let i = 0; i < w.length; i++) {
    const c = w[i]
    const l = c.toLowerCase()
    const n = w[i + 1]?.toLowerCase()
    const up = c !== l
    const emit = (cyr: string, srcLen: number) => {
      out += up ? cyr.toUpperCase() : cyr
      i += srcLen - 1
    }

    if (isApos(c)) {
      // s'h (Is'hoq) — ajratuvchi, kirillda yozilmaydi; boshqa holatda tutuq belgisi — ъ
      const prev = w[i - 1]?.toLowerCase()
      if (prev === 's' && n === 'h') continue
      if (isLetter(w[i - 1]) && isLetter(w[i + 1])) out += 'ъ'
      else out += c
      continue
    }
    if (l === 'o' && isApos(w[i + 1])) { emit('ў', 2); continue }
    if (l === 'g' && isApos(w[i + 1])) { emit('ғ', 2); continue }
    if (l === 's' && n === 'h') { emit('ш', 2); continue }
    if (l === 'c' && n === 'h') { emit('ч', 2); continue }
    if (l === 't' && n === 's' && /^tsi(ya|on)/.test(lower.slice(i))) { emit('ц', 2); continue }
    if (l === 'y') {
      // yo' → йў (yo'q, yo'l), aks holda yo → ё
      if (n === 'o' && !isApos(w[i + 2])) { emit('ё', 2); continue }
      if (n === 'u') { emit('ю', 2); continue }
      if (n === 'a') { emit('я', 2); continue }
      if (n === 'e') { emit('е', 2); continue }
    }
    if (l === 'e') {
      // So'z boshida va unlidan keyin — э, undosh keyin — е
      const prev = (w[i - 1] ?? after).toLowerCase()
      emit(!prev || VOWELS.includes(prev) ? 'э' : 'е', 1)
      continue
    }
    const s = SINGLE[l]
    if (s) emit(s, 1)
    else out += c
  }
  return out
}

// So'z: harflar, ichidagi tutuq belgilari va oxiridagi o'/g' (tog', yorug')
const WORD = /[A-Za-z]+(?:['’‘ʻʼ`][A-Za-z]+)*(?:(?<=[oOgG])['’‘ʻʼ`])?/g

function plain(text: string): string {
  return text.replace(WORD, (w, offset: number, all: string) => {
    // Domen va manzillarni (example.com, siz@...) o'zgartirmaymiz
    const next = all.slice(offset + w.length, offset + w.length + 3)
    if (all[offset - 1] === '.' || (next[0] === '.' && isLetter(next[1])) || next === '://') return w
    return word(w)
  })
}

/** Matnni kirillga o'giradi. vue-i18n {o'zgaruvchi} qismlari tegilmaydi. */
export function toCyrillic(text: string): string {
  return text
    .split(/(\{[^}]*\})/)
    .map((part, i) => (i % 2 ? part : plain(part)))
    .join('')
}

/** Obyekt/massiv ichidagi barcha matnlarni o'giradi (tarjima fayllari uchun) */
export function deepCyrillic<T>(value: T): T {
  if (typeof value === 'string') return toCyrillic(value) as T
  if (Array.isArray(value)) return value.map(deepCyrillic) as T
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, deepCyrillic(v)])) as T
  }
  return value
}
