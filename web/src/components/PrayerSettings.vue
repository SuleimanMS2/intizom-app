<script setup lang="ts">
import { LoaderCircle, MapPin } from '@lucide/vue'
import { onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { PrayerDay, Region } from '@/api/types'
import { todayISO } from '@/lib/date'
import { entryLabel, PRAYERS, prayerLabel } from '@/lib/prayer'
import { useAuth } from '@/stores/auth'
import { useUi } from '@/stores/ui'
import CollapseBox from './CollapseBox.vue'
import QazaEntry from './QazaEntry.vue'
import SmoothHeight from './SmoothHeight.vue'

const auth = useAuth()
const ui = useUi()
const { t } = useI18n()

const regions = ref<Region[]>([])
const preview = ref<PrayerDay | null>(null)
const saving = ref(false)

async function loadPreview() {
  if (!auth.user?.prayer_mode) return
  try {
    preview.value = await api<PrayerDay>('/prayer/day', { query: { date: todayISO(), region: auth.user.region } })
  } catch {
    preview.value = null
  }
}

async function save(patch: { prayer_mode?: boolean; region?: string }, message: string) {
  saving.value = true
  try {
    await auth.update(patch)
    ui.toast(message)
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    saving.value = false
  }
}

function toggle() {
  const on = !auth.user?.prayer_mode
  save({ prayer_mode: on }, on ? t('prayer.modeOn') : t('prayer.modeOff'))
}

function changeRegion(e: Event) {
  const key = (e.target as HTMLSelectElement).value
  save({ region: key }, t('prayer.regionSet', { name: t(`regions.${key}`) }))
}

watch(() => [auth.user?.prayer_mode, auth.user?.region], loadPreview)

onMounted(async () => {
  try {
    regions.value = await api<Region[]>('/prayer/regions')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
  loadPreview()
})
</script>

<template>
  <section class="card overflow-hidden">
    <div class="flex items-start gap-4 p-5">
      <span class="grid size-11 shrink-0 place-items-center rounded-2xl bg-primary-soft text-xl">🕌</span>
      <div class="min-w-0 flex-1">
        <p id="prayer-mode-label" class="font-bold">{{ t('prayer.mode') }}</p>
        <p class="mt-0.5 text-sm text-muted">
          {{ t('prayer.modeText') }}
        </p>
      </div>
      <button
        role="switch"
        :aria-checked="!!auth.user?.prayer_mode"
        aria-labelledby="prayer-mode-label"
        class="relative mt-1 h-7 w-12 shrink-0 rounded-full transition-colors duration-200 disabled:opacity-60"
        :class="auth.user?.prayer_mode ? 'bg-primary' : 'bg-line'"
        :disabled="saving"
        @click="toggle"
      >
        <span
          class="absolute top-0.5 left-0.5 grid size-6 place-items-center rounded-full bg-white shadow transition-transform duration-200"
          :class="auth.user?.prayer_mode ? 'translate-x-5' : ''"
        >
          <LoaderCircle v-if="saving" class="size-3.5 animate-spin text-muted" />
        </span>
      </button>
    </div>

    <!-- Rejim yoqilganda panel silliq ochiladi, o'chirilganda silliq yopiladi -->
    <CollapseBox :open="!!auth.user?.prayer_mode">
    <div class="space-y-4 border-t border-line bg-surface-2/40 p-5">
      <div>
        <label for="region" class="mb-1.5 flex items-center gap-1.5 text-sm font-semibold">
          <MapPin class="size-4 text-primary-strong" /> {{ t('prayer.region') }}
        </label>
        <select
          id="region"
          class="field cursor-pointer appearance-none bg-[length:1rem] bg-[right_0.9rem_center] bg-no-repeat pr-10"
          style="background-image: url(&quot;data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%236b7571' stroke-width='2'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E&quot;)"
          :value="auth.user?.region"
          :disabled="saving || !regions.length"
          @change="changeRegion"
        >
          <option v-for="r in regions" :key="r.key" :value="r.key">
            {{ t(`regions.${r.key}`) }}{{ r.jamoat_months.length ? ` · ${t('prayer.hasJamoat')}` : '' }}
          </option>
        </select>
      </div>

      <SmoothHeight>
      <div v-if="preview" class="animate-rise">
        <p class="mb-2 text-sm font-semibold text-muted">{{ t('prayer.todayTimes', { region: t(`regions.${preview.region}`) }) }}</p>
        <div class="grid grid-cols-3 gap-2 sm:grid-cols-6">
          <div class="rounded-xl bg-surface px-2 py-2 text-center">
            <p class="text-[11px] font-semibold text-muted">{{ t('prayer.sunrise') }}</p>
            <p class="font-bold tabular-nums">{{ preview.times.sunrise }}</p>
          </div>
          <div v-for="p in PRAYERS" :key="p.key" class="rounded-xl bg-surface px-2 py-2 text-center">
            <p class="text-[11px] font-semibold text-muted">{{ prayerLabel(p.key, preview.is_friday) }}</p>
            <p class="font-bold tabular-nums">{{ preview.jamoat?.[p.key] ?? preview.times[p.key] }}</p>
            <p v-if="preview.jamoat" class="text-[10px] tabular-nums text-muted">{{ entryLabel(p.key) }} {{ preview.times[p.key] }}</p>
          </div>
        </div>
        <p class="mt-2 text-xs text-muted">
          <template v-if="preview.jamoat">
            {{ t('prayer.noteJamoat') }}
          </template>
          <template v-else>
            {{ t('prayer.noteEntry') }}
          </template>
        </p>
      </div>
      </SmoothHeight>
      <QazaEntry v-if="auth.user?.prayer_mode" />
    </div>
    </CollapseBox>
  </section>
</template>
