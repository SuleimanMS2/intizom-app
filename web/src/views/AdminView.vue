<script setup lang="ts">
import {
  Ban,
  ChevronLeft,
  ChevronRight,
  LoaderCircle,
  MessageSquare,
  Search,
  ShieldCheck,
  Trash2,
  UserCheck,
  Users,
} from '@lucide/vue'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type {
  AdminStats,
  AdminUser,
  AppConfig,
  FeedbackItem,
  FeedbackKind,
  FeedbackStatus,
} from '@/api/types'
import AdminStatsPanel from '@/components/AdminStatsPanel.vue'
import { formatUpdated } from '@/lib/notes'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'

const { t } = useI18n()
const ui = useUi()
const cfgStore = useConfig()

type Tab = 'overview' | 'users' | 'feedback' | 'settings'
const tab = ref<Tab>('overview')

// ---------- Yangi takliflar soni (tab belgisi uchun) ----------
const stats = ref<AdminStats | null>(null)
async function loadStats() {
  try {
    stats.value = await api<AdminStats>('/admin/stats')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

// ---------- Foydalanuvchilar ----------
const PAGE = 20
const users = ref<AdminUser[]>([])
const usersTotal = ref(0)
const page = ref(1)
const q = ref('')
const usersLoading = ref(false)
const confirmDelete = ref<number | null>(null)
let qTimer = 0

async function loadUsers() {
  usersLoading.value = true
  try {
    const res = await api<{ total: number; items: AdminUser[] }>('/admin/users', {
      query: { q: q.value.trim() || undefined, page: page.value, size: PAGE },
    })
    users.value = res.items
    usersTotal.value = res.total
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    usersLoading.value = false
  }
}
watch(q, () => {
  window.clearTimeout(qTimer)
  qTimer = window.setTimeout(() => {
    page.value = 1
    loadUsers()
  }, 300)
})
const pages = computed(() => Math.max(1, Math.ceil(usersTotal.value / PAGE)))
function goPage(p: number) {
  page.value = Math.min(pages.value, Math.max(1, p))
  loadUsers()
}

async function setActive(u: AdminUser, active: boolean) {
  try {
    await api(`/admin/users/${u.id}`, { method: 'PATCH', body: { is_active: active } })
    u.is_active = active
    ui.toast(active ? t('admin.unblocked', { name: u.name }) : t('admin.blockedToast', { name: u.name }), 'info')
    loadStats()
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function removeUser(u: AdminUser) {
  if (confirmDelete.value !== u.id) {
    confirmDelete.value = u.id
    return
  }
  try {
    await api(`/admin/users/${u.id}`, { method: 'DELETE' })
    confirmDelete.value = null
    ui.toast(t('admin.deletedUser', { name: u.name }), 'info')
    loadUsers()
    loadStats()
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

// ---------- Takliflar ----------
const feedback = ref<FeedbackItem[]>([])
const fbStatus = ref<FeedbackStatus | ''>('new')
const fbKind = ref<FeedbackKind | ''>('')
const fbLoading = ref(false)
const notes = reactive<Record<number, string>>({})

async function loadFeedback() {
  fbLoading.value = true
  try {
    feedback.value = await api<FeedbackItem[]>('/admin/feedback', {
      query: { status: fbStatus.value || undefined, kind: fbKind.value || undefined },
    })
    for (const f of feedback.value) notes[f.id] = f.admin_note
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    fbLoading.value = false
  }
}
watch([fbStatus, fbKind], loadFeedback)

async function patchFeedback(f: FeedbackItem, body: Partial<Pick<FeedbackItem, 'status' | 'admin_note'>>) {
  try {
    const saved = await api<FeedbackItem>(`/admin/feedback/${f.id}`, { method: 'PATCH', body })
    Object.assign(f, saved)
    if (body.status) loadStats()
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}
function saveNote(f: FeedbackItem) {
  if ((notes[f.id] ?? '') !== f.admin_note) patchFeedback(f, { admin_note: notes[f.id] ?? '' })
}
async function removeFeedback(f: FeedbackItem) {
  try {
    await api(`/admin/feedback/${f.id}`, { method: 'DELETE' })
    feedback.value = feedback.value.filter((x) => x.id !== f.id)
    loadStats()
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

const STATUSES: FeedbackStatus[] = ['new', 'seen', 'done', 'rejected']
const KIND_EMOJI: Record<string, string> = { idea: '💡', bug: '🐞', other: '💬' }
const STATUS_CLS: Record<string, string> = {
  new: 'bg-accent-soft text-accent-ink',
  seen: 'bg-surface-2 text-muted',
  done: 'bg-primary-soft text-primary-strong',
  rejected: 'bg-danger-soft text-danger',
}

// ---------- Sozlamalar ----------
const settings = ref<AppConfig | null>(null)
const saving = ref(false)
async function loadSettings() {
  try {
    settings.value = await api<AppConfig>('/admin/settings')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}
async function saveSettings() {
  if (!settings.value) return
  saving.value = true
  try {
    settings.value = await api<AppConfig>('/admin/settings', { method: 'PUT', body: settings.value })
    await cfgStore.load()
    ui.toast(t('admin.settingsSaved'))
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    saving.value = false
  }
}

const FEATURES = computed(() => [
  { key: 'notes' as const, emoji: '🗒️', label: t('nav.notes') },
  { key: 'prayer' as const, emoji: '🕌', label: t('prayer.mode') },
  { key: 'stats' as const, emoji: '📊', label: t('nav.stats') },
  { key: 'timer' as const, emoji: '⏱️', label: t('nav.focus') },
  { key: 'finance' as const, emoji: '💰', label: t('nav.finance') },
  { key: 'notifications' as const, emoji: '🔔', label: t('notify.title') },
])
const TONES = ['info', 'success', 'warning'] as const
const LANGS = [
  { key: 'uz' as const, label: "O'zbekcha" },
  { key: 'ru' as const, label: 'Русский' },
  { key: 'en' as const, label: 'English' },
]

// ---------- Yuklash ----------
const loadedTabs = new Set<Tab>()
function open(tabName: Tab) {
  tab.value = tabName
  if (tabName !== 'settings') loadStats() // yangi takliflar soni doim yangi bo'lsin
  if (loadedTabs.has(tabName)) return
  loadedTabs.add(tabName)
  if (tabName === 'users') loadUsers()
  if (tabName === 'feedback') loadFeedback()
  if (tabName === 'settings') loadSettings()
}

onMounted(() => {
  loadStats()
  open('overview')
})

const TABS = computed<{ key: Tab; label: string; badge?: number }[]>(() => [
  { key: 'overview', label: t('admin.tabStats') },
  { key: 'users', label: t('admin.tabUsers') },
  { key: 'feedback', label: t('admin.tabFeedback'), badge: stats.value?.feedback_new || undefined },
  { key: 'settings', label: t('admin.tabSettings') },
])
</script>

<template>
  <div class="space-y-5">
    <header class="flex items-center gap-3">
      <span class="grid size-11 place-items-center rounded-2xl bg-accent-soft text-accent-ink"><ShieldCheck class="size-6" /></span>
      <div>
        <h1 class="text-2xl font-extrabold tracking-tight sm:text-3xl">{{ t('admin.title') }}</h1>
        <p class="text-sm text-muted">{{ t('admin.subtitle') }}</p>
      </div>
    </header>

    <div class="no-scrollbar -mx-4 flex gap-1 overflow-x-auto px-4 sm:mx-0 sm:px-0">
      <div class="inline-flex rounded-2xl bg-surface-2 p-1" role="tablist">
        <button
          v-for="tb in TABS"
          :key="tb.key"
          role="tab"
          :aria-selected="tab === tb.key"
          class="flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-xl px-3.5 py-1.5 text-sm font-semibold transition"
          :class="tab === tb.key ? 'bg-surface text-ink shadow-soft' : 'text-muted hover:text-ink'"
          @click="open(tb.key)"
        >
          {{ tb.label }}
          <span v-if="tb.badge" class="rounded-full bg-accent px-1.5 text-[11px] font-bold text-white">{{ tb.badge }}</span>
        </button>
      </div>
    </div>

    <!-- ===== Statistika ===== -->
    <KeepAlive>
      <AdminStatsPanel v-if="tab === 'overview'" />
    </KeepAlive>

    <!-- ===== Foydalanuvchilar ===== -->
    <section v-if="tab === 'users'" class="space-y-3">
      <div class="relative">
        <Search class="pointer-events-none absolute left-3.5 top-1/2 size-5 -translate-y-1/2 text-muted" />
        <input v-model="q" type="search" class="field rounded-2xl! pl-11!" :placeholder="t('admin.searchUsers')" />
      </div>
      <p class="px-1 text-xs font-semibold text-muted">{{ t('admin.found', { n: usersTotal }) }}</p>

      <div v-if="usersLoading && !users.length" class="h-40 animate-pulse rounded-[1.25rem] bg-surface-2" />
      <ul v-else class="space-y-2">
        <li v-for="u in users" :key="u.id" class="card p-4" :class="u.is_active ? '' : 'opacity-70'">
          <div class="flex flex-wrap items-start gap-3">
            <span class="grid size-10 shrink-0 place-items-center rounded-full bg-primary-soft font-bold text-primary-strong">
              {{ u.name.trim()[0]?.toUpperCase() }}
            </span>
            <div class="min-w-0 flex-1">
              <p class="flex flex-wrap items-center gap-1.5 font-bold">
                {{ u.name }}
                <span v-if="u.is_admin" class="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] font-bold text-accent-ink">Admin</span>
                <span v-if="!u.is_active" class="rounded-full bg-danger-soft px-2 py-0.5 text-[11px] font-bold text-danger">{{ t('admin.blockedBadge') }}</span>
              </p>
              <p class="truncate text-sm text-muted">{{ u.email }}</p>
              <p class="mt-1 text-xs text-muted">
                {{ t('admin.joined', { d: formatUpdated(u.created_at) }) }} ·
                {{ u.last_seen_at ? t('admin.lastSeen', { d: formatUpdated(u.last_seen_at) }) : t('admin.neverSeen') }} ·
                🌱 {{ u.habits }} · 📝 {{ u.tasks }} · 🗒️ {{ u.notes }}
              </p>
            </div>
            <div v-if="!u.is_admin" class="flex shrink-0 gap-1.5">
              <button
                class="btn px-3! py-1.5! text-sm"
                :class="u.is_active ? 'btn-ghost border border-line' : 'btn-soft'"
                @click="setActive(u, !u.is_active)"
              >
                <Ban v-if="u.is_active" class="size-4" />
                <UserCheck v-else class="size-4" />
                {{ u.is_active ? t('admin.block') : t('admin.unblock') }}
              </button>
              <button
                class="btn px-3! py-1.5! text-sm"
                :class="confirmDelete === u.id ? 'bg-danger text-white' : 'btn-ghost text-danger'"
                :title="t('admin.deleteHint')"
                @click="removeUser(u)"
              >
                <Trash2 class="size-4" />
                <span v-if="confirmDelete === u.id">{{ t('admin.confirmDelete') }}</span>
              </button>
            </div>
          </div>
        </li>
        <li v-if="!users.length" class="card px-6 py-8 text-center text-sm text-muted">
          <Users class="mx-auto mb-2 size-8" />{{ t('admin.noUsers') }}
        </li>
      </ul>

      <div v-if="pages > 1" class="flex items-center justify-center gap-2">
        <button class="icon-btn" :disabled="page <= 1" :aria-label="t('week.prevWeek')" @click="goPage(page - 1)"><ChevronLeft class="size-5" /></button>
        <span class="text-sm font-semibold tabular-nums">{{ page }} / {{ pages }}</span>
        <button class="icon-btn" :disabled="page >= pages" :aria-label="t('week.nextWeek')" @click="goPage(page + 1)"><ChevronRight class="size-5" /></button>
      </div>
    </section>

    <!-- ===== Takliflar ===== -->
    <section v-else-if="tab === 'feedback'" class="space-y-3">
      <div class="flex flex-wrap gap-1.5">
        <button
          v-for="st in ['', ...STATUSES] as const"
          :key="st || 'all'"
          class="rounded-full border px-3 py-1 text-xs font-semibold transition"
          :class="fbStatus === st ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line text-muted hover:bg-surface-2'"
          @click="fbStatus = st"
        >
          {{ st ? t(`admin.status.${st}`) : t('notes.all') }}
        </button>
        <span class="mx-1 w-px bg-line" />
        <button
          v-for="k in ['', 'idea', 'bug', 'other'] as const"
          :key="k || 'allk'"
          class="rounded-full border px-3 py-1 text-xs font-semibold transition"
          :class="fbKind === k ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line text-muted hover:bg-surface-2'"
          @click="fbKind = k"
        >
          {{ k ? `${KIND_EMOJI[k]} ${t(`feedback.${k}`)}` : t('notes.all') }}
        </button>
      </div>

      <div v-if="fbLoading && !feedback.length" class="h-40 animate-pulse rounded-[1.25rem] bg-surface-2" />
      <ul v-else class="space-y-2">
        <li v-for="f in feedback" :key="f.id" class="card p-4">
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <span class="text-base">{{ KIND_EMOJI[f.kind] }}</span>
            <span class="font-bold">{{ t(`feedback.${f.kind}`) }}</span>
            <span v-if="f.rating" class="tracking-tight">{{ '★'.repeat(f.rating) }}<span class="text-line">{{ '★'.repeat(5 - f.rating) }}</span></span>
            <span class="rounded-full px-2 py-0.5 font-bold" :class="STATUS_CLS[f.status]">{{ t(`admin.status.${f.status}`) }}</span>
            <span class="ml-auto text-muted">{{ formatUpdated(f.created_at) }}</span>
          </div>
          <p class="mt-2 whitespace-pre-line break-words">{{ f.message }}</p>
          <p class="mt-2 text-xs text-muted">
            {{ f.user_name ? `${f.user_name} · ${f.user_email}` : t('admin.deletedAuthor') }} · {{ f.platform }} · {{ f.locale.toUpperCase() }}
            <template v-if="f.app_version"> · v{{ f.app_version }}</template>
          </p>

          <div class="mt-3 flex flex-wrap items-center gap-1.5 border-t border-line pt-3">
            <button
              v-for="st in STATUSES"
              :key="st"
              class="rounded-lg px-2.5 py-1 text-xs font-semibold transition"
              :class="f.status === st ? STATUS_CLS[st] : 'text-muted hover:bg-surface-2'"
              @click="patchFeedback(f, { status: st })"
            >
              {{ t(`admin.status.${st}`) }}
            </button>
            <button class="icon-btn ml-auto size-8! hover:text-danger!" :aria-label="t('notes.delete')" @click="removeFeedback(f)">
              <Trash2 class="size-4" />
            </button>
          </div>
          <textarea
            v-model="notes[f.id]"
            rows="1"
            class="field mt-2 resize-y py-2! text-sm"
            :placeholder="t('admin.notePh')"
            @blur="saveNote(f)"
          />
        </li>
        <li v-if="!feedback.length" class="card px-6 py-8 text-center text-sm text-muted">
          <MessageSquare class="mx-auto mb-2 size-8" />{{ t('admin.noFeedback') }}
        </li>
      </ul>
    </section>

    <!-- ===== Sozlamalar ===== -->
    <section v-else-if="tab === 'settings'" class="space-y-4">
      <div v-if="!settings" class="h-60 animate-pulse rounded-[1.25rem] bg-surface-2" />
      <template v-else>
        <div class="card divide-y divide-line">
          <div class="p-5">
            <p class="font-bold">{{ t('admin.featuresTitle') }}</p>
            <p class="text-sm text-muted">{{ t('admin.featuresText') }}</p>
          </div>
          <label v-for="f in FEATURES" :key="f.key" class="flex items-center justify-between gap-3 px-5 py-3.5">
            <span class="font-semibold">{{ f.emoji }} {{ f.label }}</span>
            <input v-model="settings.features[f.key]" type="checkbox" class="size-5 accent-[var(--primary)]" />
          </label>
        </div>

        <div class="card space-y-4 p-5">
          <div class="flex items-start justify-between gap-3">
            <div>
              <p class="font-bold">{{ t('admin.announceTitle') }}</p>
              <p class="text-sm text-muted">{{ t('admin.announceText') }}</p>
            </div>
            <input v-model="settings.announcement.active" type="checkbox" class="mt-1 size-5 shrink-0 accent-[var(--primary)]" :aria-label="t('admin.announceTitle')" />
          </div>
          <div class="flex gap-1.5">
            <button
              v-for="tn in TONES"
              :key="tn"
              class="rounded-full border px-3 py-1 text-xs font-semibold transition"
              :class="settings.announcement.tone === tn ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line text-muted hover:bg-surface-2'"
              @click="settings.announcement.tone = tn"
            >
              {{ t(`admin.tone.${tn}`) }}
            </button>
          </div>
          <div v-for="lg in LANGS" :key="lg.key">
            <label :for="`ann-${lg.key}`" class="mb-1 block text-xs font-semibold text-muted">{{ lg.label }}</label>
            <textarea :id="`ann-${lg.key}`" v-model="settings.announcement.text[lg.key]" rows="2" maxlength="500" class="field resize-y text-sm" />
          </div>
        </div>

        <div class="flex justify-end">
          <button class="btn btn-primary" :disabled="saving" @click="saveSettings">
            <LoaderCircle v-if="saving" class="size-4 animate-spin" /> {{ t('common.save') }}
          </button>
        </div>
      </template>
    </section>
  </div>
</template>
