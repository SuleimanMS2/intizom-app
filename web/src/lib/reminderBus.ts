/**
 * Sayt ichidagi eslatma bannerlari (o'ng tepada). Sahifa ko'rinib turganida
 * tizim bildirishnomasi o'rniga shu banner chiqadi.
 */
import { reactive } from 'vue'
import type { ReminderExtra } from './notify'

export interface Banner {
  uid: number
  title: string
  body: string
  extra: ReminderExtra
  /** Belgilangan bandlar (odat/vazifa id'lari yoki namoz) */
  done: Set<string>
}

export const banners = reactive<Banner[]>([])
let seq = 0

export function showBanner(title: string, body: string, extra: ReminderExtra) {
  banners.unshift({ uid: ++seq, title, body, extra, done: new Set() })
  if (banners.length > 3) banners.pop()
  playDing()
}

export function dismissBanner(uid: number) {
  const i = banners.findIndex((b) => b.uid === uid)
  if (i >= 0) banners.splice(i, 1)
}

/** Ma'lumot o'zgardi (masalan, bannerdan belgilandi) — sahifalar yangilansin */
export const DATA_CHANGED = 'intizom:data-changed'
export function notifyDataChanged() {
  window.dispatchEvent(new Event(DATA_CHANGED))
}

// ---------- Yumshoq "ding" ovozi (fayl kerak emas) ----------

const SOUND_KEY = 'intizom-notify-sound'
export function soundEnabled(): boolean {
  try {
    return localStorage.getItem(SOUND_KEY) !== '0'
  } catch {
    return true
  }
}
export function setSoundEnabled(on: boolean) {
  try {
    localStorage.setItem(SOUND_KEY, on ? '1' : '0')
  } catch {
    /* e'tiborsiz */
  }
}

let ctx: AudioContext | null = null
/** force — eslatma ovozi sozlamasidan qat'i nazar (fokus taymeri o'z sozlamasiga ega) */
export function playDing(force = false) {
  if (!force && !soundEnabled()) return
  try {
    ctx ??= new AudioContext()
    const now = ctx.currentTime
    // Ikki notali yumshoq qo'ng'iroq: E6 → A6
    for (const [freq, start] of [
      [1318.5, 0],
      [1760, 0.12],
    ] as const) {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = 'sine'
      osc.frequency.value = freq
      gain.gain.setValueAtTime(0, now + start)
      gain.gain.linearRampToValueAtTime(0.12, now + start + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, now + start + 0.6)
      osc.connect(gain).connect(ctx.destination)
      osc.start(now + start)
      osc.stop(now + start + 0.65)
    }
  } catch {
    /* brauzer ovozni bloklagan bo'lishi mumkin */
  }
}
