<script setup lang="ts">
import { RotateCcw, Volume2 } from '@lucide/vue'
import { reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { playDing } from '@/lib/reminderBus'
import { FOCUS_DEFAULTS, FOCUS_LIMITS, useFocus, type FocusSettings } from '@/stores/focus'
import BaseModal from './BaseModal.vue'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const focus = useFocus()

const form = reactive<FocusSettings>({ ...focus.settings })
watch(
  () => props.open,
  (open) => {
    if (open) Object.assign(form, focus.settings)
  },
)

const TIMES = [
  { key: 'focus', label: 'focus.modeFocus', unit: 'focus.min' },
  { key: 'short', label: 'focus.modeShort', unit: 'focus.min' },
  { key: 'long', label: 'focus.modeLong', unit: 'focus.min' },
  { key: 'longEvery', label: 'focus.longEvery', unit: 'focus.pomodoros' },
] as const

const TOGGLES = [
  { key: 'autoBreak', label: 'focus.autoBreak' },
  { key: 'autoFocus', label: 'focus.autoFocus' },
  { key: 'sound', label: 'focus.sound' },
] as const

function save() {
  // Vaqt o'zgarsa va taymer boshlanmagan bo'lsa — yangi davomiylik darrov ko'rinadi
  focus.updateSettings({ ...form })
  emit('close')
}

function restore() {
  Object.assign(form, FOCUS_DEFAULTS)
}
</script>

<template>
  <BaseModal :open="open" :title="t('focus.settings')" @close="emit('close')">
    <form id="focus-settings" class="space-y-5" @submit.prevent="save">
      <section>
        <p class="mb-1 text-xs font-bold uppercase tracking-wide text-muted">{{ t('focus.time') }}</p>
        <label v-for="f in TIMES" :key="f.key" class="flex items-center justify-between gap-3 py-2">
          <span class="font-semibold">{{ t(f.label) }}</span>
          <span class="flex items-center gap-2">
            <input
              v-model.number="form[f.key]"
              type="number"
              inputmode="numeric"
              :min="FOCUS_LIMITS[f.key][0]"
              :max="FOCUS_LIMITS[f.key][1]"
              class="field w-20! py-2! text-center"
            />
            <span class="w-20 text-xs text-muted">{{ t(f.unit) }}</span>
          </span>
        </label>
      </section>

      <section class="border-t border-line pt-4">
        <p class="mb-1 text-xs font-bold uppercase tracking-wide text-muted">{{ t('focus.behaviour') }}</p>
        <label v-for="f in TOGGLES" :key="f.key" class="flex items-center justify-between gap-3 py-2">
          <span class="font-semibold">{{ t(f.label) }}</span>
          <span class="flex items-center gap-2">
            <button
              v-if="f.key === 'sound'"
              type="button"
              class="icon-btn size-8!"
              :aria-label="t('focus.soundTest')"
              :title="t('focus.soundTest')"
              @click="playDing(true)"
            >
              <Volume2 class="size-4" />
            </button>
            <input v-model="form[f.key]" type="checkbox" class="size-5 accent-[var(--primary)]" />
          </span>
        </label>
      </section>
    </form>

    <template #footer>
      <div class="flex items-center justify-between gap-3">
        <button type="button" class="btn btn-ghost px-3!" @click="restore">
          <RotateCcw class="size-4" /> {{ t('focus.defaults') }}
        </button>
        <button type="submit" form="focus-settings" class="btn btn-primary">{{ t('common.save') }}</button>
      </div>
    </template>
  </BaseModal>
</template>
