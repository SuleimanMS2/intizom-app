<script setup lang="ts">
import { Check, LoaderCircle, X } from '@lucide/vue'
import { onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import { todayISO } from '@/lib/date'
import { banners, dismissBanner, notifyDataChanged, type Banner } from '@/lib/reminderBus'
import { useUi } from '@/stores/ui'

const LIFETIME = 15_000 // banner 15 soniyada o'zi yopiladi

const { t } = useI18n()
const ui = useUi()
const busy = ref<string | null>(null)
const hovered = ref<number | null>(null)

// Har bir banner uchun yopilish taymeri (sichqoncha ustida bo'lsa kutadi)
const timers = new Map<number, { left: number; started: number; id: number }>()

function start(uid: number, left = LIFETIME) {
  stop(uid)
  timers.set(uid, { left, started: Date.now(), id: window.setTimeout(() => dismissBanner(uid), left) })
}
function stop(uid: number) {
  const tm = timers.get(uid)
  if (!tm) return
  window.clearTimeout(tm.id)
  tm.left = Math.max(1500, tm.left - (Date.now() - tm.started))
}
function pause(uid: number) {
  hovered.value = uid
  stop(uid)
}
function resume(uid: number) {
  hovered.value = null
  start(uid, timers.get(uid)?.left ?? LIFETIME)
}

watch(
  () => banners.map((b) => b.uid),
  (uids) => {
    for (const uid of uids) if (!timers.has(uid)) start(uid)
    for (const uid of [...timers.keys()]) {
      if (!uids.includes(uid)) {
        window.clearTimeout(timers.get(uid)!.id)
        timers.delete(uid)
      }
    }
  },
  { immediate: true },
)
onBeforeUnmount(() => timers.forEach((tm) => window.clearTimeout(tm.id)))

/** Bandni bajarildi deb belgilash (namoz / odat / vazifa) */
async function mark(b: Banner, key: string, run: () => Promise<unknown>) {
  if (b.done.has(key) || busy.value) return
  busy.value = `${b.uid}:${key}`
  try {
    await run()
    b.done.add(key)
    notifyDataChanged()
    const total = b.extra.kind === 'group' ? (b.extra.items?.length ?? 0) : 1
    if (b.done.size >= total) window.setTimeout(() => dismissBanner(b.uid), 1200)
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    busy.value = null
  }
}

const markPrayer = (b: Banner) =>
  mark(b, 'prayer', () => api(`/prayer/logs/${b.extra.date}/${b.extra.prayer}`, { method: 'PUT' }))
const markHabit = (b: Banner, id: number) =>
  mark(b, `habit:${id}`, () => api(`/habits/${id}/logs/${b.extra.date}`, { method: 'PUT', query: { today: todayISO() } }))
const markTask = (b: Banner, id: number) =>
  mark(b, `task:${id}`, () => api(`/tasks/${id}`, { method: 'PATCH', body: { done: true } }))

const ACCENT: Record<string, string> = { prayer: 'var(--primary)', group: 'var(--accent)', task: '#6e9fc4', test: 'var(--primary)' }
</script>

<template>
  <div
    class="pointer-events-none fixed right-3 top-[max(0.75rem,env(safe-area-inset-top))] z-[80] flex w-[min(24rem,calc(100vw-1.5rem))] flex-col gap-2.5 sm:right-5 sm:top-5"
    aria-live="assertive"
  >
    <TransitionGroup name="banner">
      <div
        v-for="b in banners"
        :key="b.uid"
        role="alert"
        class="pointer-events-auto relative overflow-hidden rounded-2xl border border-line bg-surface shadow-float"
        :style="{ '--bar': ACCENT[b.extra.kind] }"
        @mouseenter="pause(b.uid)"
        @mouseleave="resume(b.uid)"
        @focusin="pause(b.uid)"
        @focusout="resume(b.uid)"
      >
        <!-- Chap rangli chiziq -->
        <span class="absolute inset-y-0 left-0 w-1" :style="{ background: 'var(--bar)' }" aria-hidden="true" />

        <div class="flex items-start gap-3 py-3 pl-4 pr-2">
          <div class="min-w-0 flex-1">
            <p class="font-bold leading-snug">{{ b.title }}</p>
            <p v-if="b.extra.kind !== 'group'" class="mt-0.5 text-sm text-muted">{{ b.body }}</p>

            <!-- Guruh: har bir odat/vazifa alohida belgilanadi -->
            <ul v-if="b.extra.kind === 'group' && b.extra.items" class="mt-2 space-y-1">
              <li v-for="item in b.extra.items" :key="`${item.type}:${item.id}`" class="flex items-center gap-2">
                <button
                  class="grid size-6 shrink-0 place-items-center rounded-lg border-2 transition"
                  :class="b.done.has(`${item.type}:${item.id}`) ? 'border-primary bg-primary text-on-primary' : 'border-line hover:border-primary'"
                  :aria-label="`${item.label}: ${t('reminder.done')}`"
                  :disabled="b.done.has(`${item.type}:${item.id}`)"
                  @click="item.type === 'habit' ? markHabit(b, item.id) : markTask(b, item.id)"
                >
                  <LoaderCircle v-if="busy === `${b.uid}:${item.type}:${item.id}`" class="size-3.5 animate-spin" />
                  <Check v-else-if="b.done.has(`${item.type}:${item.id}`)" class="animate-pop size-3.5" :stroke-width="3" />
                </button>
                <span class="min-w-0 truncate text-sm" :class="b.done.has(`${item.type}:${item.id}`) ? 'text-muted line-through' : ''">
                  {{ item.label }}
                </span>
              </li>
            </ul>

            <!-- Namoz va vazifa: bitta tugma -->
            <button
              v-if="b.extra.kind === 'prayer' || b.extra.kind === 'task'"
              class="mt-2 inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-sm font-semibold transition"
              :class="b.done.size ? 'bg-primary text-on-primary' : 'bg-primary-soft text-primary-strong hover:brightness-95'"
              :disabled="b.done.size > 0"
              @click="b.extra.kind === 'prayer' ? markPrayer(b) : markTask(b, b.extra.taskId!)"
            >
              <LoaderCircle v-if="busy?.startsWith(`${b.uid}:`)" class="size-3.5 animate-spin" />
              <Check v-else class="size-3.5" :stroke-width="3" />
              {{ b.extra.kind === 'prayer' ? t('reminder.prayed') : t('reminder.done') }}
            </button>
          </div>

          <button class="icon-btn size-8! shrink-0" :aria-label="t('common.close')" @click="dismissBanner(b.uid)">
            <X class="size-4" />
          </button>
        </div>

        <!-- Qolgan vaqt chizig'i -->
        <span
          class="banner-timer absolute bottom-0 left-0 h-0.5"
          :style="{ background: 'var(--bar)', animationPlayState: hovered === b.uid ? 'paused' : 'running' }"
          aria-hidden="true"
        />
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.banner-timer {
  width: 100%;
  opacity: 0.6;
  transform-origin: left;
  animation: banner-timer 15s linear forwards;
}
@keyframes banner-timer {
  to {
    transform: scaleX(0);
  }
}
.banner-enter-active,
.banner-leave-active {
  transition: all 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.banner-enter-from {
  opacity: 0;
  transform: translateX(110%);
}
.banner-leave-to {
  opacity: 0;
  transform: translateX(40%) scale(0.96);
}
.banner-leave-active {
  position: absolute;
  width: 100%;
}
.banner-move {
  transition: transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
}
</style>
