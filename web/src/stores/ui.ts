import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Toast {
  id: number
  text: string
  kind: 'success' | 'error' | 'info'
  action?: { label: string; run: () => void }
}

const THEME_KEY = 'intizom-theme'

function applyTheme(dark: boolean) {
  document.documentElement.classList.toggle('dark', dark)
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute('content', dark ? '#131917' : '#F6F4EF')
}

export const useUi = defineStore('ui', () => {
  const toasts = ref<Toast[]>([])
  const dark = ref(document.documentElement.classList.contains('dark'))
  applyTheme(dark.value)
  let seq = 0

  function toast(text: string, kind: Toast['kind'] = 'success', action?: Toast['action']) {
    const id = ++seq
    toasts.value.push({ id, text, kind, action })
    if (toasts.value.length > 3) toasts.value.shift()
    window.setTimeout(() => dismiss(id), action ? 7000 : 2800)
  }

  function dismiss(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  function setDark(value: boolean) {
    dark.value = value
    applyTheme(value)
    try {
      localStorage.setItem(THEME_KEY, value ? 'dark' : 'light')
    } catch {
      /* e'tiborsiz */
    }
  }

  /** Sahifa butun kenglikni egallaydi (masalan, odatlar ro'yxati) */
  const wide = ref(false)

  return { toasts, toast, dismiss, dark, setDark, wide }
})
