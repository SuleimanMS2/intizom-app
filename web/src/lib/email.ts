// Email manzilidagi imlo xatolarini aniqlash (backend/app/email_check.py bilan bir xil qoidalar)

const KNOWN_DOMAINS = [
  'gmail.com',
  'googlemail.com',
  'mail.ru',
  'inbox.ru',
  'list.ru',
  'bk.ru',
  'yandex.ru',
  'yandex.com',
  'ya.ru',
  'rambler.ru',
  'yahoo.com',
  'outlook.com',
  'hotmail.com',
  'live.com',
  'icloud.com',
  'me.com',
  'proton.me',
  'protonmail.com',
  'umail.uz',
]

const PROVIDER_ZONE: Record<string, string> = {
  gmail: 'gmail.com',
  googlemail: 'googlemail.com',
  yahoo: 'yahoo.com',
  outlook: 'outlook.com',
  hotmail: 'hotmail.com',
  icloud: 'icloud.com',
}

const GMAIL_LOCAL = /^[a-z0-9](?:[a-z0-9.]*[a-z0-9])?$/

// Damerau–Levenshtein masofasi
function distance(a: string, b: string): number {
  let prev2: number[] = []
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    const cur = [i]
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1))
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cur[j] = Math.min(cur[j], prev2[j - 2] + 1)
    }
    prev2 = prev
    prev = cur
  }
  return prev[b.length]
}

function suggestDomain(domain: string): string | null {
  domain = domain.toLowerCase()
  if (KNOWN_DOMAINS.includes(domain)) return null
  const name = domain.split('.')[0]
  if (PROVIDER_ZONE[name] && domain !== PROVIDER_ZONE[name]) return PROVIDER_ZONE[name]
  let best: string | null = null
  let bestD = 3
  for (const known of KNOWN_DOMAINS) {
    const d = distance(domain, known)
    const limit = known.length <= 7 ? 1 : 2
    if (d <= limit && d < bestD) {
      best = known
      bestD = d
    }
  }
  return best
}

/** Domen imlo xatosiga o'xshasa — to'g'rilangan to'liq manzilni qaytaradi ("ali@gmial.com" → "ali@gmail.com"). */
export function suggestEmail(email: string): string | null {
  const at = email.lastIndexOf('@')
  if (at < 1) return null
  const domain = email.slice(at + 1).trim()
  if (!domain.includes('.') || domain.endsWith('.')) {
    // "ali@gmail" — zona yozilmagan
    const fix = PROVIDER_ZONE[domain.replace(/\.$/, '').toLowerCase()]
    return fix ? `${email.slice(0, at)}@${fix}` : null
  }
  const fix = suggestDomain(domain)
  return fix ? `${email.slice(0, at)}@${fix}` : null
}

/** gmail.com manzili Gmail qoidalariga mos kelmasa — true. */
export function badGmail(email: string): boolean {
  const [local, domain] = [email.slice(0, email.lastIndexOf('@')), email.slice(email.lastIndexOf('@') + 1)].map((s) =>
    s.toLowerCase(),
  )
  if (domain !== 'gmail.com' && domain !== 'googlemail.com') return false
  const name = local.split('+')[0]
  const len = name.replaceAll('.', '').length
  return !GMAIL_LOCAL.test(name) || name.includes('..') || len < 6 || len > 30
}
