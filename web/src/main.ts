import '@fontsource-variable/manrope'
import './style.css'

import { createPinia } from 'pinia'
import { createApp, watch } from 'vue'
import { App as CapApp } from '@capacitor/app'
import { LocalNotifications } from '@capacitor/local-notifications'
import { setMutationHandler, setUnauthorizedHandler } from '@/api/client'
import { i18n } from '@/i18n'
import router from '@/router'
import { isNative, rescheduleAll, scheduleSoon, setNotifyFeature, setWebClickHandler, webSupported, type ReminderExtra } from '@/lib/notify'
import { showBanner } from '@/lib/reminderBus'
import { useAuth } from '@/stores/auth'
import App from './App.vue'

const app = createApp(App)
app.use(createPinia())
app.use(i18n)
app.use(router)

setUnauthorizedHandler(() => {
  useAuth().logout()
  if (!router.currentRoute.value.meta.guest) router.replace({ name: 'login' })
})

// ---------- Lokal bildirishnomalar (faqat telefondagi ilovada) ----------
const REMINDER_PATHS = /^\/(habits|tasks|auth\/me|prayer)/
setMutationHandler((path) => {
  if (REMINDER_PATHS.test(path)) scheduleSoon()
})

if (isNative()) {
  router.isReady().then(() => {
    if (useAuth().isAuthed) void rescheduleAll()
  })
  // Fondan qaytganda (yangi kun boshlangan bo'lishi mumkin)
  CapApp.addListener('appStateChange', ({ isActive }) => {
    if (isActive && useAuth().isAuthed) scheduleSoon(800)
  })
  // Bildirishnoma bosilsa — "Bugun" sahifasi
  LocalNotifications.addListener('localNotificationActionPerformed', (a) => {
    router.push({ name: a.notification.extra?.kind === 'focus' ? 'focus' : 'today' })
  })
  // Ilova ochiq turganida kelgan eslatma — ilova ichida ham banner
  LocalNotifications.addListener('localNotificationReceived', (n) => {
    // Fokus taymeri ilova ichida o'zi xabar beradi
    if (n.extra?.kind === 'focus') return
    showBanner(n.title, n.body, (n.extra ?? { kind: 'test' }) as ReminderExtra)
  })
} else if (webSupported()) {
  // Web: sahifa ochiq turganida eslatmalar; soatda bir yangilab turiladi (yangi kun, o'zgarishlar)
  setWebClickHandler(() => router.push({ name: 'today' }))
  router.isReady().then(() => {
    if (useAuth().isAuthed) void rescheduleAll()
  })
  window.setInterval(() => {
    if (useAuth().isAuthed) void rescheduleAll()
  }, 60 * 60 * 1000)
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && useAuth().isAuthed) scheduleSoon(800)
  })
}

// Admin sozlamalari (bo'limlar, e'lon): ishga tushganda va har 10 daqiqada
import('@/stores/config').then(({ useConfig }) => {
  const cfg = useConfig()
  // Eslatmalar admin kaliti bilan boshqariladi: o'zgarsa — qayta rejalashtirish (o'chsa — bekor qilish)
  watch(
    () => cfg.config.features.notifications,
    (on) => {
      setNotifyFeature(on)
      if (useAuth().isAuthed) scheduleSoon(0)
    },
  )
  void cfg.load()
  window.setInterval(() => void cfg.load(), 10 * 60 * 1000)
})

app.mount('#app')
