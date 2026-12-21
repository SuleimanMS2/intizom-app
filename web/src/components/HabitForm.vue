<script setup lang="ts">
import { Archive, ArchiveRestore, Check, LoaderCircle, Trash2 } from '@lucide/vue'
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { Habit, HabitInput, TimeOfDay } from '@/api/types'
import { weekdaysShort } from '@/lib/date'
import { COLOR_KEYS, colorName, EMOJIS, HABIT_COLORS, templates, timeOfDay, type Template } from '@/lib/habits'
import { afterLabel, PERIOD_TO_PRAYER, PRAYERS } from '@/lib/prayer'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'
import BaseModal from './BaseModal.vue'
import CollapseBox from './CollapseBox.vue'

const props = defineProps<{ open: boolean; habit?: Habit | null; today: string }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const ui = useUi()
const auth = useAuth()
const cfg = useConfig()
/** Namoz rejimi yoqilgan va admin bo'limni o'chirmagan */
const prayerOn = computed(() => !!auth.user?.prayer_mode && cfg.config.features.prayer)
const { t, locale } = useI18n()

// Namoz rejimida odat namozga bog'lanadi, aks holda kun qismiga
const timeOptions = computed<{ key: TimeOfDay; label: string; emoji: string }[]>(() => {
  void locale.value
  return prayerOn.value
    ? [
        ...PRAYERS.map((p) => ({ key: p.key, label: afterLabel(p.key), emoji: p.emoji })),
        { key: 'anytime', label: t('common.anytime'), emoji: '✨' },
      ]
    : timeOfDay()
})

const ideas = computed(() => {
  void locale.value
  return templates()
})
const weekdays = computed(() => {
  void locale.value
  return weekdaysShort()
})

const blank = (): HabitInput => ({
  name: '',
  icon: '✨',
  color: 'sage',
  time_of_day: 'anytime',
  days: [0, 1, 2, 3, 4, 5, 6],
  cue: '',
  two_minute: '',
})

const form = reactive<HabitInput>(blank())
const saving = ref(false)
const error = ref('')
const showEmoji = ref(false)
const confirmDelete = ref(false)
const nameInput = ref<HTMLInputElement | null>(null)
const isEdit = computed(() => !!props.habit)

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    const h = props.habit
    Object.assign(
      form,
      h
        ? { name: h.name, icon: h.icon, color: h.color, time_of_day: h.time_of_day, days: [...h.days], cue: h.cue, two_minute: h.two_minute }
        : blank(),
    )
    error.value = ''
    showEmoji.value = false
    confirmDelete.value = false
    await nextTick()
    if (!h) nameInput.value?.focus()
  },
)

function useTemplate(tpl: Template) {
  const time_of_day = prayerOn.value ? (PERIOD_TO_PRAYER[tpl.time_of_day] ?? tpl.time_of_day) : tpl.time_of_day
  Object.assign(form, { ...tpl, time_of_day, days: [0, 1, 2, 3, 4, 5, 6] })
}

function toggleDay(d: number) {
  if (form.days.includes(d)) {
    if (form.days.length > 1) form.days = form.days.filter((x) => x !== d)
  } else {
    form.days = [...form.days, d].sort()
  }
}

const presets = computed(() => {
  void locale.value
  return [
    { label: t('form.presetEveryday'), days: [0, 1, 2, 3, 4, 5, 6] },
    { label: t('form.presetWork'), days: [0, 1, 2, 3, 4] },
    { label: t('form.presetMWF'), days: [0, 2, 4] },
    { label: t('form.presetTTS'), days: [1, 3, 5] },
    { label: t('form.presetWeekend'), days: [5, 6] },
  ]
})
const sameDays = (a: number[], b: number[]) => a.length === b.length && a.every((x, i) => x === b[i])

async function save() {
  if (!form.name.trim()) {
    error.value = t('form.nameRequired')
    nameInput.value?.focus()
    return
  }
  saving.value = true
  error.value = ''
  try {
    if (props.habit) {
      await api(`/habits/${props.habit.id}`, { method: 'PATCH', body: form })
      ui.toast(t('form.updated'))
    } else {
      await api('/habits', { method: 'POST', body: { ...form, start_date: props.today } })
      ui.toast(t('form.added'))
    }
    emit('saved')
    emit('close')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}

async function setArchived(archived: boolean) {
  if (!props.habit) return
  try {
    await api(`/habits/${props.habit.id}`, { method: 'PATCH', body: { archived } })
    ui.toast(archived ? t('form.archived') : t('form.restored'), 'info')
    emit('saved')
    emit('close')
  } catch (e) {
    error.value = errorMessage(e)
  }
}

async function remove() {
  if (!props.habit) return
  if (!confirmDelete.value) {
    confirmDelete.value = true
    return
  }
  try {
    await api(`/habits/${props.habit.id}`, { method: 'DELETE' })
    ui.toast(t('form.deleted'), 'info')
    emit('saved')
    emit('close')
  } catch (e) {
    error.value = errorMessage(e)
  }
}
</script>

<template>
  <BaseModal :open="open" :title="isEdit ? t('form.editTitle') : t('form.newTitle')" @close="emit('close')">
    <form id="habit-form" class="space-y-5" @submit.prevent="save">
      <!-- Tayyor g'oyalar: aylantirishsiz, hammasi bir qarashda ko'rinadi -->
      <div v-if="!isEdit">
        <p class="mb-2 text-sm font-semibold text-muted">{{ t('form.ideas') }}</p>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="tpl in ideas"
            :key="tpl.name"
            type="button"
            class="tint-softer flex items-center gap-1.5 whitespace-nowrap rounded-full border px-3 py-1.5 text-sm font-medium transition hover:tint-soft"
            :class="form.name === tpl.name ? 'tint-border tint-soft' : 'border-line'"
            :style="{ '--c': HABIT_COLORS[tpl.color] }"
            :aria-pressed="form.name === tpl.name"
            @click="useTemplate(tpl)"
          >
            <span class="text-base leading-none">{{ tpl.icon }}</span>
            {{ tpl.name }}
            <Check v-if="form.name === tpl.name" class="tint-text size-3.5 shrink-0" :stroke-width="3" />
          </button>
        </div>
      </div>

      <div>
        <label for="habit-name" class="mb-1.5 block text-sm font-semibold">{{ t('form.name') }}</label>
        <div class="flex gap-2">
          <button
            type="button"
            class="tint-soft grid size-12 shrink-0 place-items-center rounded-2xl border border-line text-2xl transition hover:scale-105"
            :style="{ '--c': HABIT_COLORS[form.color] }"
            :aria-label="t('form.chooseIcon')"
            :aria-expanded="showEmoji"
            @click="showEmoji = !showEmoji"
          >
            {{ form.icon }}
          </button>
          <input
            id="habit-name"
            ref="nameInput"
            v-model="form.name"
            class="field"
            :placeholder="t('form.namePh')"
            maxlength="100"
            autocomplete="off"
          />
        </div>
        <CollapseBox :open="showEmoji">
        <div class="mt-2 grid grid-cols-8 gap-1 rounded-2xl border border-line bg-bg/60 p-2">
          <button
            v-for="e in EMOJIS"
            :key="e"
            type="button"
            class="grid aspect-square place-items-center rounded-xl text-xl transition hover:bg-surface-2"
            :class="form.icon === e ? 'bg-primary-soft ring-2 ring-primary/50' : ''"
            @click="form.icon = e; showEmoji = false"
          >
            {{ e }}
          </button>
        </div>
        </CollapseBox>
      </div>

      <div>
        <p class="mb-1.5 text-sm font-semibold">{{ t('form.color') }}</p>
        <div class="flex flex-wrap gap-2.5">
          <button
            v-for="c in COLOR_KEYS"
            :key="c"
            type="button"
            class="size-9 rounded-full ring-offset-2 ring-offset-surface transition hover:scale-110"
            :class="form.color === c ? 'ring-2 ring-[color:var(--c)] scale-110' : ''"
            :style="{ '--c': HABIT_COLORS[c], background: HABIT_COLORS[c] }"
            :aria-label="colorName(c)"
            :aria-pressed="form.color === c"
            @click="form.color = c"
          />
        </div>
      </div>

      <div>
        <p class="mb-1.5 text-sm font-semibold">{{ prayerOn ? t('form.whenPrayer') : t('form.whenPeriod') }}</p>
        <div class="grid gap-2" :class="timeOptions.length > 4 ? 'grid-cols-2 sm:grid-cols-3' : 'grid-cols-2 sm:grid-cols-4'">
          <button
            v-for="opt in timeOptions"
            :key="opt.key"
            type="button"
            class="flex items-center justify-center gap-1.5 rounded-xl border px-2 py-2.5 text-sm font-medium transition"
            :class="form.time_of_day === opt.key ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line hover:bg-surface-2'"
            @click="form.time_of_day = opt.key"
          >
            <span>{{ opt.emoji }}</span>{{ opt.label }}
          </button>
        </div>
      </div>

      <div>
        <div class="mb-1.5 flex items-baseline justify-between gap-2">
          <p class="text-sm font-semibold">{{ t('form.whichDays') }}</p>
          <p class="text-xs font-semibold text-primary-strong">
            {{ form.days.length === 7 ? t('days.everyday') : t('days.perWeek', { n: form.days.length }) }}
          </p>
        </div>
        <div class="mb-2 flex flex-wrap gap-1.5">
          <button
            v-for="p in presets"
            :key="p.label"
            type="button"
            class="rounded-full border px-3 py-1 text-xs font-semibold transition"
            :class="sameDays(form.days, p.days) ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line text-muted hover:bg-surface-2'"
            @click="form.days = [...p.days]"
          >
            {{ p.label }}
          </button>
        </div>
        <div class="grid grid-cols-7 gap-1.5">
          <button
            v-for="(d, i) in weekdays"
            :key="d"
            type="button"
            class="rounded-xl py-2.5 text-sm font-bold transition"
            :class="form.days.includes(i) ? 'bg-primary text-on-primary' : 'bg-surface-2 text-muted hover:text-ink'"
            :aria-pressed="form.days.includes(i)"
            @click="toggleDay(i)"
          >
            {{ d }}
          </button>
        </div>
      </div>

      <div class="space-y-4 rounded-2xl bg-surface-2/60 p-4">
        <div>
          <label for="habit-cue" class="block text-sm font-semibold">{{ t('form.cue') }}</label>
          <p class="mb-1.5 text-xs text-muted">{{ t('form.cueHint') }}</p>
          <input id="habit-cue" v-model="form.cue" class="field" :placeholder="t('form.cuePh')" maxlength="200" />
        </div>
        <div>
          <label for="habit-2min" class="block text-sm font-semibold">{{ t('form.two') }}</label>
          <p class="mb-1.5 text-xs text-muted">{{ t('form.twoHint') }}</p>
          <input id="habit-2min" v-model="form.two_minute" class="field" :placeholder="t('form.twoPh')" maxlength="200" />
        </div>
      </div>

      <p v-if="error" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger">{{ error }}</p>

      <div v-if="habit" class="flex flex-wrap gap-2 border-t border-line pt-4">
        <button type="button" class="btn btn-ghost text-sm" @click="setArchived(!habit.archived)">
          <ArchiveRestore v-if="habit.archived" class="size-4" />
          <Archive v-else class="size-4" />
          {{ habit.archived ? t('form.unarchive') : t('form.archive') }}
        </button>
        <button
          type="button"
          class="btn text-sm"
          :class="confirmDelete ? 'bg-danger text-white' : 'btn-ghost text-danger'"
          @click="remove"
        >
          <Trash2 class="size-4" />
          {{ confirmDelete ? t('form.confirmDelete') : t('form.delete') }}
        </button>
      </div>
    </form>

    <template #footer>
      <div class="flex gap-2">
        <button type="button" class="btn btn-ghost flex-1 border border-line" @click="emit('close')">{{ t('common.cancel') }}</button>
        <button type="submit" form="habit-form" class="btn btn-primary flex-[2]" :disabled="saving">
          <LoaderCircle v-if="saving" class="size-4 animate-spin" />
          {{ isEdit ? t('common.save') : t('form.submitNew') }}
        </button>
      </div>
    </template>
  </BaseModal>
</template>
