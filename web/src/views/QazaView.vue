<script setup lang="ts">
import { Minus, Plus, SlidersHorizontal } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { QazaItem, QazaPrayer, QazaState } from '@/api/types'
import CollapseBox from '@/components/CollapseBox.vue'
import HoldButton from '@/components/HoldButton.vue'
import QazaSetup from '@/components/QazaSetup.vue'
import { groupNum, SKY } from '@/lib/qaza'
import { useUi } from '@/stores/ui'

const { t } = useI18n()
const ui = useUi()

const state = ref<QazaState | null>(null)
const loading = ref(true)
const editing = ref(false)
const open = ref<QazaPrayer | null>(null)
const hintKey = ref(0)
const confirmReset = ref(false)

const PACE_KEY = 'intizom-qaza-pace'
const pace = ref(readPace())
function readPace() {
  try {
    return Math.min(10, Math.max(1, Number(localStorage.getItem(PACE_KEY)) || 1))
  } catch {
    return 1
  }
}
function setPace(n: number) {
  pace.value = Math.min(10, Math.max(1, n))
  try {
    localStorage.setItem(PACE_KEY, String(pace.value))
  } catch {
    /* e'tiborsiz */
  }
}

const tz = () => new Date().getTimezoneOffset()
const name = (p: QazaPrayer) => (p === 'witr' ? t('qaza.witr') : t(`prayer.names.${p}`))

const items = computed(() => state.value?.items ?? [])
const remaining = computed(() => items.value.reduce((s, i) => s + i.remaining, 0))
const total = computed(() => items.value.reduce((s, i) => s + i.total, 0))
const done = computed(() => items.value.reduce((s, i) => s + i.done, 0))
const percent = computed(() => (total.value ? Math.floor((done.value / total.value) * 1000) / 10 : 0))
const allDone = computed(() => total.value > 0 && remaining.value === 0)
const showSetup = computed(() => !loading.value && (!state.value?.plan || editing.value))

/** Qatorlar chetidagi "kun osmoni" — tongdan vitrgacha */
const sky = computed(() => {
  const list = items.value.map((i) => SKY[i.prayer])
  return `linear-gradient(${list.join(', ')})`
})

const eta = computed(() => {
  const max = Math.max(0, ...items.value.map((i) => i.remaining))
  const days = Math.ceil(max / pace.value)
  if (days < 30) return t('qaza.paceLess')
  const y = Math.floor(days / 365)
  const m = Math.round((days % 365) / 30.44)
  const parts = [y ? t('qaza.years', { n: y }) : '', m ? t('qaza.months', { n: m }) : ''].filter(Boolean)
  return t('qaza.paceEta', { time: parts.join(' ') || t('qaza.months', { n: 1 }) })
})

async function load() {
  try {
    state.value = await api<QazaState>('/qaza', { query: { tz: tz() } })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function adjust(prayer: QazaPrayer, kind: 'done' | 'added', delta: number) {
  return (state.value = await api<QazaState>(`/qaza/${prayer}/adjust`, {
    method: 'POST',
    body: { kind, delta },
    query: { tz: tz() },
  }))
}

async function act(item: QazaItem, kind: 'done' | 'added') {
  try {
    const s = await adjust(item.prayer, kind, 1)
    const left = s.items.find((i) => i.prayer === item.prayer)?.remaining ?? 0
    const text = kind === 'done' ? t('qaza.readToast', { name: name(item.prayer), n: groupNum(left) }) : t('qaza.addToast', { name: name(item.prayer) })
    ui.toast(text, 'success', { label: t('qaza.undo'), run: () => undo([item.prayer], kind) })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function actDay() {
  const targets = items.value.filter((i) => i.remaining > 0).map((i) => i.prayer)
  try {
    for (const p of targets) await adjust(p, 'done', 1)
    ui.toast(t('qaza.dayToast'), 'success', { label: t('qaza.undo'), run: () => undo(targets, 'done') })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
    await load()
  }
}

async function undo(prayers: QazaPrayer[], kind: 'done' | 'added') {
  try {
    for (const p of prayers) await adjust(p, kind, -1)
    ui.toast(t('qaza.undone'), 'info')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

function toggle(p: QazaPrayer) {
  open.value = open.value === p ? null : p
}

function onSaved(s: QazaState) {
  state.value = s
  editing.value = false
  open.value = null
  ui.toast(t('qaza.saved'))
}

async function reset() {
  try {
    await api('/qaza', { method: 'DELETE' })
    state.value = { plan: null, days: 0, items: [], today_done: 0, week_done: 0 }
    confirmReset.value = false
    editing.value = false
    ui.toast(t('qaza.resetDone'), 'info')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}
</script>

<template>
  <div class="qaza mx-auto max-w-2xl">
    <!-- Sarlavha: sakkiz qirrali yulduz naqshi bilan -->
    <header class="relative mb-6 flex items-start justify-between gap-4">
      <div>
        <RouterLink to="/profile" class="text-xs font-bold uppercase tracking-[0.14em] text-accent-ink hover:underline">{{ t('qaza.eyebrow') }}</RouterLink>
        <h1 class="mt-1 text-[1.9rem] font-extrabold leading-tight tracking-tight sm:text-4xl">{{ t('qaza.title') }}</h1>
      </div>
      <svg class="star" viewBox="0 0 100 100" aria-hidden="true">
        <g fill="none" stroke="currentColor" stroke-width="1.4">
          <rect x="22" y="22" width="56" height="56" />
          <rect x="22" y="22" width="56" height="56" transform="rotate(45 50 50)" />
          <circle cx="50" cy="50" r="17" />
          <circle cx="50" cy="50" r="40" stroke-dasharray="2 5" />
        </g>
      </svg>
    </header>

    <div v-if="loading" class="space-y-3" aria-hidden="true">
      <div class="h-28 animate-pulse rounded-3xl bg-surface-2" />
      <div class="h-72 animate-pulse rounded-3xl bg-surface-2" />
    </div>

    <QazaSetup v-else-if="showSetup" :state="state" @saved="onSaved" @cancel="editing = false" />

    <template v-else-if="state">
      <!-- Umumiy son -->
      <section class="hero">
        <div class="min-w-0">
          <p v-if="allDone" class="text-2xl font-extrabold tracking-tight text-primary-strong">{{ t('qaza.allDone') }}</p>
          <template v-else>
            <p class="big tabular-nums">{{ groupNum(remaining) }}</p>
            <p class="-mt-1 text-sm font-semibold text-muted">{{ t('qaza.left') }}</p>
          </template>
          <p v-if="allDone" class="mt-1 max-w-md text-sm text-muted">{{ t('qaza.allDoneText') }}</p>
        </div>
        <div class="flex shrink-0 flex-col items-end gap-1 text-right text-[13px] font-semibold">
          <span class="text-primary-strong">{{ t('qaza.percent', { p: percent }) }}</span>
          <span class="text-muted">{{ t('qaza.todayN', { n: state.today_done }) }}</span>
          <span class="text-muted">{{ t('qaza.weekN', { n: state.week_done }) }}</span>
        </div>
        <div class="meter" role="progressbar" :aria-valuenow="percent" aria-valuemin="0" aria-valuemax="100" :aria-label="t('qaza.percent', { p: percent })">
          <span :style="{ width: `${Math.max(percent, done ? 1 : 0)}%` }" />
        </div>
      </section>

      <!-- Bir kunlik qazo -->
      <div v-if="!allDone" class="day-row">
        <HoldButton :size="56" :label="t('qaza.dayAria')" @confirm="actDay" @tap="hintKey++">
          <span class="text-lg font-extrabold">×{{ items.length }}</span>
        </HoldButton>
        <div class="min-w-0">
          <p class="font-bold">{{ t('qaza.day') }}</p>
          <p class="text-[13px] text-muted">{{ t('qaza.dayText') }}</p>
        </div>
      </div>

      <!-- Namozlar: chetida tongdan tungacha osmon -->
      <section class="ledger" :style="{ '--sky': sky }">
        <div v-for="item in items" :key="item.prayer" class="row" :class="{ 'is-open': open === item.prayer }">
          <button class="row-head" :aria-expanded="open === item.prayer" @click="toggle(item.prayer)">
            <span class="min-w-0 flex-1">
              <span class="block text-[17px] font-bold">{{ name(item.prayer) }}</span>
              <span class="block text-[13px] text-muted">
                {{ t('qaza.doneTotal', { n: groupNum(item.done) }) }} · {{ t('qaza.ofTotal', { total: groupNum(item.total) }) }}
              </span>
            </span>
            <Transition name="tick" mode="out-in">
              <span v-if="item.remaining === 0 && item.total > 0" key="fin" class="text-sm font-bold text-primary-strong">{{ t('qaza.finished') }}</span>
              <span v-else :key="item.remaining" class="count tabular-nums">{{ groupNum(item.remaining) }}</span>
            </Transition>
          </button>
          <div class="line" aria-hidden="true">
            <span :style="{ width: item.total ? `${(item.done / item.total) * 100}%` : '0%', background: SKY[item.prayer] }" />
          </div>

          <CollapseBox :open="open === item.prayer">
            <div class="tray">
              <div class="flex flex-col items-center gap-1.5">
                <HoldButton :size="48" tone="quiet" :label="t('qaza.addAria', { name: name(item.prayer) })" @confirm="act(item, 'added')" @tap="hintKey++">
                  <Plus class="size-5" />
                </HoldButton>
                <span class="text-[11px] font-semibold leading-tight text-muted">{{ t('qaza.add') }}<br />{{ t('qaza.addHint') }}</span>
              </div>
              <p :key="hintKey" class="hint" :class="{ nudge: hintKey > 0 }">{{ t('qaza.holdHint') }}</p>
              <div class="flex flex-col items-center gap-1.5">
                <HoldButton :size="76" :disabled="item.remaining === 0" :label="t('qaza.readAria', { name: name(item.prayer) })" @confirm="act(item, 'done')" @tap="hintKey++">
                  <Minus class="size-7" :stroke-width="2.5" />
                </HoldButton>
                <span class="text-xs font-bold">{{ t('qaza.read') }}</span>
              </div>
            </div>
          </CollapseBox>
        </div>
      </section>

      <!-- Sur'at: qachon tugaydi -->
      <p v-if="!allDone" class="pace">
        {{ t('qaza.paceBefore') }}
        <span class="stepper">
          <button type="button" :aria-label="t('qaza.paceFewer')" :disabled="pace <= 1" @click="setPace(pace - 1)"><Minus class="size-3.5" /></button>
          <b class="tabular-nums">{{ pace }}</b>
          <button type="button" :aria-label="t('qaza.paceMore')" :disabled="pace >= 10" @click="setPace(pace + 1)"><Plus class="size-3.5" /></button>
        </span>
        {{ t('qaza.paceAfter') }} <b>{{ eta }}</b>
      </p>

      <footer class="mt-8 flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-line pt-4 text-sm">
        <button class="inline-flex items-center gap-1.5 font-semibold text-primary-strong hover:underline" @click="editing = true">
          <SlidersHorizontal class="size-4" /> {{ t('qaza.edit') }}
        </button>
        <span v-if="!confirmReset" class="ml-auto">
          <button class="font-semibold text-muted hover:text-danger" @click="confirmReset = true">{{ t('qaza.reset') }}</button>
        </span>
        <span v-else class="ml-auto flex flex-wrap items-center gap-2">
          <span class="text-danger">{{ t('qaza.resetConfirm') }}</span>
          <button class="btn btn-ghost px-3! py-1.5!" @click="confirmReset = false">{{ t('qaza.cancel') }}</button>
          <button class="btn bg-danger px-3! py-1.5! text-white" @click="reset">{{ t('qaza.resetYes') }}</button>
        </span>
      </footer>
    </template>
  </div>
</template>

<style scoped>
.star {
  width: 4.25rem;
  height: 4.25rem;
  flex-shrink: 0;
  color: var(--accent);
  opacity: 0.55;
  animation: turn 90s linear infinite;
}
@keyframes turn {
  to {
    transform: rotate(360deg);
  }
}

.hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 0.75rem 1rem;
}
.big {
  font-size: clamp(3rem, 13vw, 4.5rem);
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.04em;
}
.meter {
  flex-basis: 100%;
  height: 6px;
  border-radius: 9999px;
  background: var(--surface-2);
  overflow: hidden;
}
.meter span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #f0b48c, var(--primary));
  transition: width 0.6s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.day-row {
  margin-top: 1.5rem;
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 0.6rem 1rem 0.6rem 0.6rem;
  border-radius: 9999px;
  border: 1px dashed var(--line);
  width: fit-content;
  max-width: 100%;
}

.ledger {
  position: relative;
  margin-top: 1.25rem;
  border-radius: 1.5rem;
  background: var(--surface);
  border: 1px solid var(--line);
  overflow: hidden;
}
.ledger::before {
  content: '';
  position: absolute;
  inset: 0 auto 0 0;
  width: 6px;
  background: var(--sky);
}
.row + .row {
  border-top: 1px solid var(--line);
}
.row-head {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 1rem;
  padding: 0.95rem 1.25rem 0.75rem 1.5rem;
  text-align: left;
  transition: background-color 0.2s;
}
.row-head:hover,
.is-open .row-head {
  background: color-mix(in oklab, var(--surface-2) 55%, transparent);
}
.count {
  font-size: 1.65rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.line {
  margin: 0 1.25rem 0 1.5rem;
  height: 2px;
  background: var(--surface-2);
  border-radius: 2px;
  overflow: hidden;
}
.line span {
  display: block;
  height: 100%;
  transition: width 0.5s ease;
}
.tray {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1rem 1.5rem 1.25rem 1.75rem;
  text-align: center;
}
.hint {
  flex: 1;
  max-width: 15rem;
  font-size: 12.5px;
  line-height: 1.4;
  color: var(--muted);
}
.hint.nudge {
  animation: nudge 0.45s ease;
  color: var(--accent-ink);
}
@keyframes nudge {
  20%,
  60% {
    transform: translateX(-4px);
  }
  40%,
  80% {
    transform: translateX(4px);
  }
}

.pace {
  margin-top: 1.25rem;
  font-size: 14.5px;
  line-height: 2.1;
  color: var(--muted);
}
.pace b {
  color: var(--ink);
}
.stepper {
  display: inline-flex;
  align-items: center;
  gap: 0.15rem;
  margin: 0 0.25rem;
  padding: 0.1rem;
  border-radius: 9999px;
  background: var(--surface-2);
  vertical-align: middle;
}
.stepper button {
  display: grid;
  place-items: center;
  width: 1.6rem;
  height: 1.6rem;
  border-radius: 9999px;
  color: var(--ink);
}
.stepper button:hover:not(:disabled) {
  background: var(--surface);
}
.stepper button:disabled {
  opacity: 0.3;
}
.stepper b {
  min-width: 1.4rem;
  text-align: center;
}

.tick-enter-active,
.tick-leave-active {
  transition: transform 0.22s ease, opacity 0.22s ease;
}
.tick-enter-from {
  transform: translateY(40%);
  opacity: 0;
}
.tick-leave-to {
  transform: translateY(-40%);
  opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
  .star {
    animation: none;
  }
}
</style>
