import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { t } from '@/i18n'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { Capacitor } from '@capacitor/core'

declare module 'vue-router' {
  interface RouteMeta {
    guest?: boolean
    /** titles.* tarjima kaliti */
    title?: string
    /** Admin o'chirib qo'yishi mumkin bo'lgan bo'lim */
    feature?: 'notes' | 'stats' | 'prayer' | 'timer' | 'finance'
    /** Foydalanuvchi profilda o'zi yoqadigan bo'lim */
    userPref?: 'show_stats' | 'show_finance'
    /** Hamma uchun ochiq (kirgan va kirmagan) */
    public?: boolean
    /** Faqat administrator uchun */
    admin?: boolean
  }
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/welcome',
      name: 'landing',
      component: () => import('@/views/LandingView.vue'),
      meta: { public: true, title: 'landing' },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/AuthView.vue'),
      props: { mode: 'login' },
      meta: { guest: true, title: 'login' },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/AuthView.vue'),
      props: { mode: 'register' },
      meta: { guest: true, title: 'register' },
    },
    {
      path: '/',
      component: () => import('@/layouts/AppLayout.vue'),
      children: [
        { path: '', name: 'today', component: () => import('@/views/TodayView.vue'), meta: { title: 'today' } },
        { path: 'habits', name: 'habits', component: () => import('@/views/HabitsView.vue'), meta: { title: 'habits' } },
        { path: 'focus', name: 'focus', component: () => import('@/views/FocusView.vue'), meta: { title: 'focus', feature: 'timer' } },
        { path: 'finance', name: 'finance', component: () => import('@/views/FinanceView.vue'), meta: { title: 'finance', feature: 'finance', userPref: 'show_finance' } },
        { path: 'notes', name: 'notes', component: () => import('@/views/NotesView.vue'), meta: { title: 'notes', feature: 'notes' } },
        { path: 'notes/:id', name: 'note', component: () => import('@/views/NoteEditorView.vue'), props: true, meta: { title: 'notes', feature: 'notes' } },
        { path: 'stats', name: 'stats', component: () => import('@/views/StatsView.vue'), meta: { title: 'stats', feature: 'stats', userPref: 'show_stats' } },
        { path: 'qaza', name: 'qaza', component: () => import('@/views/QazaView.vue'), meta: { title: 'qaza', feature: 'prayer' } },
        { path: 'profile', name: 'profile', component: () => import('@/views/ProfileView.vue'), meta: { title: 'profile' } },
        { path: 'admin', name: 'admin', component: () => import('@/views/AdminView.vue'), meta: { title: 'admin', admin: true } },
      ],
    },
    // Eski o'zbekcha manzillar (saqlangan havolalar ishlashi uchun)
    ...[
      ['/kirish', '/login'],
      ['/royxat', '/register'],
      ['/odatlar', '/habits'],
      ['/statistika', '/stats'],
      ['/profil', '/profile'],
    ].map(([from, to]): RouteRecordRaw => ({ path: from, redirect: (r) => ({ path: to, query: r.query }) })),
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: (to) =>
    to.hash
      ? // Sahifa almashish animatsiyasi tugashini kutib, kerakli bo'limga
        new Promise((resolve) => setTimeout(() => resolve({ el: to.hash, top: 16, behavior: 'smooth' }), 380))
      : { top: 0 },
})

router.beforeEach(async (to) => {
  const auth = useAuth()
  if (!auth.ready) await auth.init()
  if (to.meta.public) return
  if (!to.meta.guest && !auth.isAuthed) {
    // Saytga birinchi kirgan mehmon — tanishtiruv sahifasi (telefon ilovasida darrov kirish)
    if (to.name === 'today' && !Capacitor.isNativePlatform()) return { name: 'landing' }
    return { name: 'login', query: to.fullPath !== '/' ? { next: to.fullPath } : undefined }
  }
  if (to.meta.guest && auth.isAuthed) return { name: 'today' }
  if (to.meta.admin && !auth.user?.is_admin) return { name: 'today' }
  if (to.meta.feature) {
    const cfg = useConfig()
    if (!cfg.loaded) await cfg.load()
    if (!cfg.config.features[to.meta.feature]) return { name: 'today' }
  }
  // Foydalanuvchi o'chirib qo'ygan bo'lim — profilga, u yerda yoqib olish mumkin
  if (to.meta.userPref && !auth.user?.[to.meta.userPref]) return { name: 'profile', hash: '#sections' }
})

export function updateTitle() {
  const key = router.currentRoute.value.meta.title
  // Landing sarlavhasida "Intizom" so'zi allaqachon bor
  if (key === 'landing') document.title = t('titles.landing')
  else document.title = key ? `${t(`titles.${key}`)} · Intizom` : 'Intizom'
}

router.afterEach(() => updateTitle())

export default router
