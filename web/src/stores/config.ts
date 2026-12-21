import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/api/client'
import type { AppConfig } from '@/api/types'

const DEFAULTS: AppConfig = {
  features: { notes: true, prayer: true, stats: true, timer: true, finance: true, notifications: false },
  announcement: { active: false, tone: 'info', text: { uz: '', ru: '', en: '' }, version: 0 },
}

const DISMISS_KEY = 'intizom-announcement-dismissed'

/** Admin boshqaradigan sozlamalar: qaysi bo'limlar yoqilgan va e'lon */
export const useConfig = defineStore('config', () => {
  const config = ref<AppConfig>(structuredClone(DEFAULTS))
  const loaded = ref(false)
  const dismissed = ref<number>(readDismissed())

  async function load() {
    try {
      config.value = await api<AppConfig>('/config')
    } catch {
      /* server javob bermasa — standart sozlamalar */
    } finally {
      loaded.value = true
    }
  }

  function dismissAnnouncement() {
    dismissed.value = config.value.announcement.version
    try {
      localStorage.setItem(DISMISS_KEY, String(dismissed.value))
    } catch {
      /* e'tiborsiz */
    }
  }

  return { config, loaded, dismissed, load, dismissAnnouncement }
})

function readDismissed(): number {
  try {
    return Number(localStorage.getItem(DISMISS_KEY) || 0)
  } catch {
    return 0
  }
}
