export type Prayer = 'fajr' | 'dhuhr' | 'asr' | 'maghrib' | 'isha'
export type TimeOfDay = 'morning' | 'afternoon' | 'evening' | 'anytime' | Prayer
export type HabitColor = 'sage' | 'sky' | 'lavender' | 'peach' | 'sand' | 'rose' | 'teal'

export interface User {
  id: number
  email: string
  name: string
  identity: string
  prayer_mode: boolean
  region: string
  /** Statistika va Moliya menyuda ko'rinadimi (profilda yoqiladi) */
  show_stats: boolean
  show_finance: boolean
  is_admin: boolean
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface HabitInput {
  name: string
  icon: string
  color: HabitColor
  time_of_day: TimeOfDay
  days: number[]
  cue: string
  two_minute: string
  start_date?: string
}

export interface Habit extends HabitInput {
  id: number
  archived: boolean
  sort_order: number
  start_date: string
  scheduled: boolean
  done: boolean
  current_streak: number
  best_streak: number
  total_done: number
  rate_30: number
  recent: string[]
}

export interface Task {
  id: number
  title: string
  date: string
  time: string | null
  slot: Prayer | null
  done: boolean
  important: boolean
  sort_order: number
  created_at: string
}

export interface DaySummary {
  date: string
  total: number
  done: number
}

export interface HeatDay {
  date: string
  scheduled: number
  done: number
}

export interface HabitStat {
  id: number
  name: string
  icon: string
  color: HabitColor
  current_streak: number
  best_streak: number
  total_done: number
  rate_30: number
}

export interface Stats {
  today: string
  habits_active: number
  today_scheduled: number
  today_done: number
  best_streak: number
  total_done: number
  avg_rate_30: number
  tasks_done_30: number
  tasks_total_30: number
  prayers_done_7: number
  heatmap: HeatDay[]
  weekdays: number[]
  habits: HabitStat[]
}

export interface Region {
  key: string
  name: string
  jamoat_months: string[]
}

export interface PrayerDay {
  date: string
  region: string
  region_name: string
  times: Record<Prayer | 'sunrise', string>
  jamoat: Record<Prayer, string> | null
  done: Prayer[]
  is_friday: boolean
}

export type NoteColor = 'default' | HabitColor
export type NoteFont = 'sans' | 'serif' | 'mono'
export type NoteSize = 'sm' | 'md' | 'lg'

interface NoteBase {
  id: number
  title: string
  color: NoteColor
  font: NoteFont
  font_size: NoteSize
  pinned: boolean
  archived: boolean
  checks_total: number
  checks_done: number
  created_at: string
  updated_at: string
}

export interface NoteSummary extends NoteBase {
  preview: string
}

export interface Note extends NoteBase {
  /** TipTap (ProseMirror) JSON */
  content: string
  content_text: string
}

// ---------- Umumiy sozlamalar (admin boshqaradi) ----------

export interface Features {
  notes: boolean
  prayer: boolean
  stats: boolean
  timer: boolean
  finance: boolean
  notifications: boolean
}

export type AnnouncementTone = 'info' | 'success' | 'warning'

export interface Announcement {
  active: boolean
  tone: AnnouncementTone
  text: { uz: string; ru: string; en: string }
  version: number
}

export interface AppConfig {
  features: Features
  announcement: Announcement
}

// ---------- Fokus (pomodoro) ----------

export interface FocusSession {
  id: number
  date: string
  started_at: string
  minutes: number
  label: string
  habit_id: number | null
  task_id: number | null
}

export interface FocusTotal {
  count: number
  minutes: number
}

export interface FocusStats {
  today: FocusTotal
  week: FocusTotal
  month: FocusTotal
  avg_daily: number
  week_days: (FocusTotal & { date: string })[]
  recent: FocusSession[]
}

// ---------- Fikr-mulohaza va admin ----------

export type FeedbackKind = 'idea' | 'bug' | 'other'
export type FeedbackStatus = 'new' | 'seen' | 'done' | 'rejected'

export interface FeedbackItem {
  id: number
  kind: FeedbackKind
  message: string
  rating: number | null
  platform: string
  app_version: string
  locale: string
  status: FeedbackStatus
  admin_note: string
  user_id: number | null
  user_name: string | null
  user_email: string | null
  created_at: string
  updated_at: string
}

export interface AdminStats {
  users_total: number
  users_new_7d: number
  active_today: number
  active_7d: number
  blocked: number
  feedback_new: number
  feedback_total: number
  habits_total: number
  tasks_total: number
  notes_total: number
}

export type AdminRange = 7 | 30 | 90

export interface AdminDayPoint {
  day: string
  active: number
  actions: number
  signups: number
}

export interface AdminCount {
  key: string
  label: string
  value: number
}

export interface AdminUsage {
  habits_active: number
  habit_checkins: number
  tasks_created: number
  tasks_done: number
  focus_sessions: number
  focus_minutes: number
  finance_entries: number
  notes_total: number
  notes_created: number
  prayers_marked: number
  prayer_mode_users: number
  qaza_done: number
  feedback_total: number
  feedback_new: number
  feedback_period: number
}

export interface AdminAnalytics {
  range: AdminRange
  today: string
  online: number
  today_seen: number
  today_signups: number
  today_actions: number
  users_total: number
  users_new: number
  users_active: number
  wau: number
  mau: number
  blocked: number
  actions: number
  days: AdminDayPoint[]
  features: AdminCount[]
  top_users: AdminCount[]
  regions: AdminCount[]
  usage: AdminUsage
  recent_users: AdminUser[]
}

export interface AdminUser {
  id: number
  email: string
  name: string
  is_admin: boolean
  is_active: boolean
  prayer_mode: boolean
  region: string
  created_at: string
  last_seen_at: string | null
  habits: number
  tasks: number
  notes: number
}

export type QazaPrayer = Prayer | 'witr'

export interface QazaPlan {
  mode: 'calc' | 'manual'
  puberty_year: number | null
  puberty_month: number | null
  regular_year: number | null
  regular_month: number | null
  haid_days: number
  nifas_days: number
  include_witr: boolean
}

export interface QazaItem {
  prayer: QazaPrayer
  total: number
  done: number
  remaining: number
}

export interface QazaState {
  plan: QazaPlan | null
  days: number
  items: QazaItem[]
  today_done: number
  week_done: number
}

// ---------- Moliya ----------

export type FinanceKind = 'expense' | 'income'

export interface FinanceCategory {
  id: number
  kind: FinanceKind
  /** Standart kategoriya kaliti (nomi tarjimadan); o'zingiz yaratganda — null */
  key: string | null
  name: string
  icon: string
  color: HabitColor
  archived: boolean
}

export interface FinanceEntry {
  id: number
  kind: FinanceKind
  /** So'mda, butun son */
  amount: number
  category_id: number | null
  date: string
  note: string
}

export interface FinanceCategoryTotal {
  category_id: number | null
  kind: FinanceKind
  total: number
  count: number
}

export interface FinanceDay {
  date: string
  income: number
  expense: number
}

export interface FinanceSummary {
  start: string
  end: string
  income: number
  expense: number
  balance: number
  count: number
  by_category: FinanceCategoryTotal[]
  days: FinanceDay[]
  prev_income: number
  prev_expense: number
}

// ---------- API kalitlar (MCP) ----------

export interface ApiToken {
  id: number
  name: string
  prefix: string
  last_used_at: string | null
  created_at: string
}

export interface ApiTokenCreated extends ApiToken {
  token: string
}
