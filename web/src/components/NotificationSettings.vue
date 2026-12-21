<script setup lang="ts">
import { Bell, BellRing, CircleAlert, LoaderCircle } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  ensurePermission,
  exactAlarmGranted,
  getNotifySettings,
  isNative,
  notifySupported,
  openExactAlarmSetting,
  rescheduleAll,
  saveNotifySettings,
  sendTest,
} from '@/lib/notify'
import { setSoundEnabled, soundEnabled } from '@/lib/reminderBus'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'
import CollapseBox from './CollapseBox.vue'

const { t } = useI18n()
const ui = useUi()
const auth = useAuth()
const native = isNative()
/** Telefonda yoki Notification API'li brauzerda ishlaydi */
const supported = notifySupported()
/** Admin kaliti o'chiq bo'lsa — "Tez orada" (keyinchalik premium funksiya) */
const cfg = useConfig()
const available = computed(() => cfg.config.features.notifications)

const s = reactive(getNotifySettings())
const busy = ref(false)
const scheduled = ref<number | null>(null)
const exact = ref(true)
const BEFORE = [0, 5, 10, 15, 30]
const sound = ref(soundEnabled())
function toggleSound() {
  sound.value = !sound.value
  setSoundEnabled(sound.value)
}

async function apply() {
  saveNotifySettings({ ...s })
  busy.value = true
  scheduled.value = await rescheduleAll()
  busy.value = false
}

async function toggleMaster() {
  if (!s.enabled) {
    const ok = await ensurePermission()
    if (!ok) {
      ui.toast(native ? t('notify.denied') : t('notify.webDenied'), 'error')
      return
    }
    s.enabled = true
    exact.value = await exactAlarmGranted()
  } else {
    s.enabled = false
  }
  await apply()
}

function set<K extends keyof typeof s>(key: K, value: (typeof s)[K]) {
  s[key] = value
  void apply()
}

async function test() {
  const ok = await sendTest()
  ui.toast(ok ? t('notify.testSent') : native ? t('notify.denied') : t('notify.webDenied'), ok ? 'info' : 'error')
}

async function refreshExact() {
  if (document.visibilityState === 'visible' && s.enabled) exact.value = await exactAlarmGranted()
}

onMounted(async () => {
  if (!supported) return
  if (s.enabled && available.value) {
    exact.value = await exactAlarmGranted()
    scheduled.value = await rescheduleAll()
  }
  // Sozlamalardan ruxsat berib qaytilganda yangilash
  document.addEventListener('visibilitychange', refreshExact)
})
onBeforeUnmount(() => document.removeEventListener('visibilitychange', refreshExact))

</script>

<template>
  <section class="card overflow-hidden">
    <div class="flex items-start gap-4 p-5">
      <span class="grid size-11 shrink-0 place-items-center rounded-2xl bg-accent-soft text-accent-ink">
        <BellRing class="size-5" />
      </span>
      <div class="min-w-0 flex-1">
        <p id="notify-label" class="font-bold">{{ t('notify.title') }}</p>
        <p class="mt-0.5 text-sm text-muted">{{ native ? t('notify.text') : supported ? t('notify.webText') : t('notify.webOnly') }}</p>
      </div>
      <span
        v-if="!available"
        class="mt-1 shrink-0 whitespace-nowrap rounded-full bg-accent-soft px-2.5 py-1 text-xs font-bold text-accent-ink"
      >
        {{ t('notify.soon') }}
      </span>
      <button
        v-else-if="supported"
        role="switch"
        :aria-checked="s.enabled"
        aria-labelledby="notify-label"
        class="relative mt-1 h-7 w-12 shrink-0 rounded-full transition-colors duration-200"
        :class="s.enabled ? 'bg-primary' : 'bg-line'"
        :disabled="busy"
        @click="toggleMaster"
      >
        <span
          class="absolute left-0.5 top-0.5 grid size-6 place-items-center rounded-full bg-white shadow transition-transform duration-200"
          :class="s.enabled ? 'translate-x-5' : ''"
        >
          <LoaderCircle v-if="busy" class="size-3.5 animate-spin text-muted" />
        </span>
      </button>
    </div>

    <CollapseBox :open="available && supported && s.enabled">
      <div class="space-y-4 border-t border-line bg-surface-2/40 p-5">
        <!-- Aniq vaqt ruxsati (Android 12+) -->
        <div v-if="!exact" class="flex items-start gap-3 rounded-xl bg-accent-soft p-3 text-sm">
          <CircleAlert class="mt-0.5 size-4 shrink-0 text-accent-ink" />
          <div class="flex-1">
            <p class="font-semibold">{{ t('notify.exactTitle') }}</p>
            <p class="mt-0.5 text-muted">{{ t('notify.exactText') }}</p>
            <button class="btn btn-soft mt-2 px-3! py-1.5! text-sm" @click="openExactAlarmSetting">{{ t('notify.exactBtn') }}</button>
          </div>
        </div>

        <!-- Namoz -->
        <div v-if="auth.user?.prayer_mode">
          <label class="flex items-center justify-between gap-3">
            <span class="font-semibold">🕌 {{ t('notify.prayers') }}</span>
            <input type="checkbox" class="size-5 accent-[var(--primary)]" :checked="s.prayers" @change="set('prayers', !s.prayers)" />
          </label>
          <CollapseBox :open="s.prayers">
            <p class="mb-1.5 mt-2 text-xs font-semibold text-muted">{{ t('notify.before') }}</p>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="m in BEFORE"
                :key="m"
                class="rounded-full border px-3 py-1 text-xs font-semibold transition"
                :class="s.prayerBefore === m ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line text-muted hover:bg-surface-2'"
                @click="set('prayerBefore', m)"
              >
                {{ m ? t('notify.minutes', { m }) : t('notify.onTime') }}
              </button>
            </div>
          </CollapseBox>
        </div>

        <label class="flex items-center justify-between gap-3">
          <span>
            <span class="block font-semibold">🌱 {{ t('notify.habits') }}</span>
            <span class="block text-xs text-muted">{{ t('notify.habitsHint') }}</span>
          </span>
          <input type="checkbox" class="size-5 shrink-0 accent-[var(--primary)]" :checked="s.habits" @change="set('habits', !s.habits)" />
        </label>

        <label class="flex items-center justify-between gap-3">
          <span>
            <span class="block font-semibold">📝 {{ t('notify.tasks') }}</span>
            <span class="block text-xs text-muted">{{ t('notify.tasksHint') }}</span>
          </span>
          <input type="checkbox" class="size-5 shrink-0 accent-[var(--primary)]" :checked="s.tasks" @change="set('tasks', !s.tasks)" />
        </label>

        <label class="flex items-center justify-between gap-3">
          <span>
            <span class="block font-semibold">🔊 {{ t('notify.sound') }}</span>
            <span class="block text-xs text-muted">{{ t('notify.soundHint') }}</span>
          </span>
          <input type="checkbox" class="size-5 shrink-0 accent-[var(--primary)]" :checked="sound" @change="toggleSound" />
        </label>

        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
          <p class="flex items-center gap-1.5 text-xs text-muted">
            <Bell class="size-3.5" />
            {{ scheduled === null ? '…' : t('notify.scheduled', { n: scheduled }) }}
          </p>
          <button class="btn btn-soft px-3! py-1.5! text-sm" @click="test">{{ t('notify.test') }}</button>
        </div>
      </div>
    </CollapseBox>
  </section>
</template>
