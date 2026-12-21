import { langTag, t } from '@/i18n'

const TOKEN_KEY = 'intizom-token'
const ENV_BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? ''
const API_KEY = 'intizom-api-url'

/** Server manzili: ilovada qo'lda o'rnatilgan bo'lsa o'sha, aks holda build vaqtidagisi */
export function getApiBase(): string {
  try {
    return localStorage.getItem(API_KEY) || ENV_BASE
  } catch {
    return ENV_BASE
  }
}

export function setApiBase(url: string | null) {
  try {
    if (url) localStorage.setItem(API_KEY, url.replace(/\/+$/, ''))
    else localStorage.removeItem(API_KEY)
  } catch {
    /* e'tiborsiz */
  }
}

/** Server ishlayaptimi (ulanishni tekshirish uchun) */
export async function pingServer(base: string): Promise<boolean> {
  try {
    const ctrl = new AbortController()
    const timer = setTimeout(() => ctrl.abort(), 5000)
    const res = await fetch(new URL(`${base.replace(/\/+$/, '')}/api/health`, window.location.origin), { signal: ctrl.signal })
    clearTimeout(timer)
    return res.ok
  } catch {
    return false
  }
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
  }
}

let onUnauthorized: (() => void) | null = null
let onMutation: ((path: string) => void) | null = null
/** Ma'lumot o'zgartiruvchi muvaffaqiyatli so'rovdan keyin (eslatmalarni yangilash uchun) */
export function setMutationHandler(fn: (path: string) => void) {
  onMutation = fn
}
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn
}

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setToken(token: string | null) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* saqlab bo'lmasa ham ilova ishlashda davom etadi */
  }
}

type Query = Record<string, string | number | boolean | null | undefined>

export async function api<T>(
  path: string,
  opts: { method?: string; body?: unknown; query?: Query } = {},
): Promise<T> {
  const url = new URL(`${getApiBase()}/api${path}`, window.location.origin)
  for (const [k, v] of Object.entries(opts.query ?? {})) {
    if (v !== undefined && v !== null) url.searchParams.set(k, String(v))
  }

  const headers: Record<string, string> = { 'Accept-Language': langTag() }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (opts.body !== undefined) headers['Content-Type'] = 'application/json'

  let res: Response
  try {
    res = await fetch(url, {
      method: opts.method ?? 'GET',
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    })
  } catch {
    throw new ApiError(0, t('errors.network'))
  }

  if (res.status === 401 && token) onUnauthorized?.()

  if (!res.ok) {
    let message = t('errors.generic')
    try {
      const data = await res.json()
      if (typeof data.detail === 'string') message = data.detail
      else if (Array.isArray(data.detail)) message = validationMessage(data.detail)
    } catch {
      /* JSON bo'lmagan javob */
    }
    throw new ApiError(res.status, message)
  }

  if ((opts.method ?? 'GET') !== 'GET') onMutation?.(path)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

const FIELDS = ['email', 'password', 'name', 'title', 'time', 'days']

function validationMessage(detail: { loc?: (string | number)[] }[]): string {
  const field = detail[0]?.loc?.at(-1)
  return typeof field === 'string' && FIELDS.includes(field)
    ? t('errors.invalidField', { field: t(`fields.${field}`) })
    : t('errors.invalid')
}

export function errorMessage(e: unknown): string {
  return e instanceof ApiError ? e.message : t('errors.generic')
}
