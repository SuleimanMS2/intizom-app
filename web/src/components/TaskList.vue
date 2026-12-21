<script setup lang="ts">
import { ArrowRight, Check, Clock, Plus, Star, Trash2 } from '@lucide/vue'
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { Prayer, PrayerDay, Task } from '@/api/types'
import { addDays } from '@/lib/date'
import { afterLabel, blockEnd, blockOf, formatDuration, planTimes, PRAYERS, toMin } from '@/lib/prayer'
import { useUi } from '@/stores/ui'
import CollapseBox from './CollapseBox.vue'

const props = defineProps<{ date: string; prayerDay?: PrayerDay | null }>()
const tasks = defineModel<Task[]>('tasks', { required: true })
const emit = defineEmits<{ changed: [] }>()
const ui = useUi()
const { t } = useI18n()

const title = ref('')
const time = ref('')
const slot = ref<Prayer | null>(null)
const important = ref(false)
const adding = ref(false)
const showTime = ref(false)
const editingId = ref<number | null>(null)
const editText = ref('')
const editInput = ref<HTMLInputElement[] | null>(null)
const titleInput = ref<HTMLInputElement | null>(null)

const sorted = computed(() =>
  [...tasks.value].sort((a, b) => {
    if (a.done !== b.done) return a.done ? 1 : -1
    if (a.important !== b.important) return a.important ? -1 : 1
    if (a.time !== b.time) {
      if (!a.time) return 1
      if (!b.time) return -1
      return a.time.localeCompare(b.time)
    }
    return a.sort_order - b.sort_order || a.id - b.id
  }),
)
const doneCount = computed(() => tasks.value.filter((t) => t.done).length)

interface Section {
  key: Prayer | 'none' | 'all'
  label?: string
  range?: string
  free?: string
  items: Task[]
}

// Namoz rejimida vazifalar namoz bo'laklariga bo'linadi
const sections = computed<Section[]>(() => {
  const day = props.prayerDay
  if (!day) return [{ key: 'all', items: sorted.value }]
  const times = planTimes(day)
  const blockKey = (t: Task): Prayer | 'none' => t.slot ?? (t.time ? blockOf(t.time, times) : 'none')
  const none: Section = { key: 'none', label: t('common.anytime'), items: sorted.value.filter((t) => blockKey(t) === 'none') }
  const blocks: Section[] = PRAYERS.map((p) => {
    const start = times[p.key]
    const end = blockEnd(p.key, times)
    return {
      key: p.key,
      label: afterLabel(p.key, day.is_friday),
      range: end ? `${start}–${end}` : t('tasks.from', { t: start }),
      free: end ? formatDuration(toMin(end) - toMin(start)) : undefined,
      items: sorted.value.filter((t) => blockKey(t) === p.key),
    }
  })
  return none.items.length ? [none, ...blocks] : blocks
})

function replace(task: Task) {
  tasks.value = tasks.value.map((t) => (t.id === task.id ? task : t))
}

function addTo(p: Prayer) {
  slot.value = p
  titleInput.value?.focus()
}

async function add() {
  const text = title.value.trim()
  if (!text || adding.value) return
  adding.value = true
  try {
    const task = await api<Task>('/tasks', {
      method: 'POST',
      body: {
        title: text,
        date: props.date,
        time: time.value || null,
        slot: props.prayerDay ? slot.value : null,
        important: important.value,
      },
    })
    tasks.value = [...tasks.value, task]
    title.value = ''
    time.value = ''
    important.value = false
    showTime.value = false
    emit('changed')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    adding.value = false
  }
}

async function patch(task: Task, body: Partial<Task>) {
  const before = { ...task }
  replace({ ...task, ...body })
  try {
    replace(await api<Task>(`/tasks/${task.id}`, { method: 'PATCH', body }))
    emit('changed')
  } catch (e) {
    replace(before)
    ui.toast(errorMessage(e), 'error')
  }
}

function toggle(task: Task) {
  if (!task.done) navigator.vibrate?.(8)
  patch(task, { done: !task.done })
}

async function moveTomorrow(task: Task) {
  try {
    await api<Task>(`/tasks/${task.id}`, { method: 'PATCH', body: { date: addDays(task.date, 1) } })
    tasks.value = tasks.value.filter((t) => t.id !== task.id)
    ui.toast(t('tasks.moved'), 'info')
    emit('changed')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function remove(task: Task) {
  try {
    await api(`/tasks/${task.id}`, { method: 'DELETE' })
    tasks.value = tasks.value.filter((t) => t.id !== task.id)
    emit('changed')
    ui.toast(t('tasks.deleted'), 'info', { label: t('common.undo'), run: () => restore(task) })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function restore(task: Task) {
  try {
    let t = await api<Task>('/tasks', {
      method: 'POST',
      body: { title: task.title, date: task.date, time: task.time, slot: task.slot, important: task.important },
    })
    if (task.done) t = await api<Task>(`/tasks/${t.id}`, { method: 'PATCH', body: { done: true } })
    if (t.date === props.date) tasks.value = [...tasks.value, t]
    emit('changed')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}

async function startEdit(task: Task) {
  editingId.value = task.id
  editText.value = task.title
  await nextTick()
  editInput.value?.[0]?.focus()
}

function saveEdit(task: Task) {
  const text = editText.value.trim()
  editingId.value = null
  if (text && text !== task.title) patch(task, { title: text })
}
</script>

<template>
  <section class="card p-4 sm:p-5">
    <div class="mb-3 flex items-center justify-between">
      <h2 class="text-lg font-bold">{{ t('tasks.title') }}</h2>
      <span v-if="tasks.length" class="rounded-full bg-surface-2 px-2.5 py-1 text-xs font-semibold text-muted">
        {{ doneCount }} / {{ tasks.length }}
      </span>
    </div>

    <form class="mb-3 rounded-2xl border border-line bg-bg/60 p-1.5 focus-within:border-primary" @submit.prevent="add">
      <div class="flex items-center gap-1">
        <Plus class="ml-2 size-5 shrink-0 text-muted" />
        <input
          ref="titleInput"
          v-model="title"
          class="min-w-0 flex-1 bg-transparent px-2 py-2 text-base outline-none placeholder:text-muted/80"
          :placeholder="t('tasks.placeholder')"
          maxlength="200"
          :aria-label="t('tasks.newTask')"
        />
        <button
          type="button"
          class="icon-btn size-9!"
          :class="showTime || time ? 'text-primary-strong!' : ''"
          :aria-label="t('tasks.addTime')"
          @click="showTime = !showTime"
        >
          <Clock class="size-4.5" />
        </button>
        <button
          type="button"
          class="icon-btn size-9!"
          :class="important ? 'text-accent!' : ''"
          :aria-pressed="important"
          :aria-label="t('tasks.important')"
          @click="important = !important"
        >
          <Star class="size-4.5" :fill="important ? 'currentColor' : 'none'" />
        </button>
        <button type="submit" class="btn btn-primary px-3! py-2!" :aria-label="t('tasks.addAria')" :disabled="!title.trim() || adding">
          <Plus class="size-5 sm:hidden" />
          <span class="max-sm:hidden">{{ t('tasks.add') }}</span>
        </button>
      </div>

      <CollapseBox :open="!!prayerDay">
      <div class="no-scrollbar flex items-center gap-1.5 overflow-x-auto px-1.5 pb-1 pt-2">
        <button
          type="button"
          class="shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold transition"
          :class="slot === null ? 'bg-primary text-on-primary' : 'bg-surface-2 text-muted hover:text-ink'"
          @click="slot = null"
        >
          {{ t('common.anytime') }}
        </button>
        <button
          v-for="p in PRAYERS"
          :key="p.key"
          type="button"
          class="shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold transition"
          :class="slot === p.key ? 'bg-primary text-on-primary' : 'bg-surface-2 text-muted hover:text-ink'"
          @click="slot = p.key"
        >
          {{ p.emoji }} {{ afterLabel(p.key, !!prayerDay?.is_friday) }}
        </button>
      </div>
      </CollapseBox>

      <CollapseBox :open="showTime">
      <div class="flex items-center gap-2 px-2 pb-1 pt-2">
        <span class="text-sm text-muted">{{ t('tasks.time') }}</span>
        <input v-model="time" type="time" class="field w-auto! py-1.5! text-sm" :aria-label="t('tasks.timeAria')" />
        <button v-if="time" type="button" class="text-sm text-muted underline" @click="time = ''">{{ t('tasks.removeTime') }}</button>
      </div>
      </CollapseBox>
    </form>

    <div
      v-if="!tasks.length && !prayerDay"
      class="rounded-2xl border border-dashed border-line px-4 py-6 text-center text-sm text-muted"
    >
      {{ t('tasks.empty') }}
    </div>

    <div v-else class="space-y-3">
      <div v-for="sec in sections" :key="sec.key">
        <div v-if="sec.label" class="mb-1 flex items-center gap-2 px-2">
          <span class="text-sm font-bold">{{ sec.label }}</span>
          <span v-if="sec.range" class="text-xs tabular-nums text-muted">{{ sec.range }}</span>
          <span v-if="sec.free && !sec.items.length" class="text-xs text-muted/80">· {{ t('tasks.free', { d: sec.free }) }}</span>
          <button
            v-if="sec.key !== 'none' && sec.key !== 'all'"
            class="icon-btn ml-auto size-7! rounded-lg!"
            :aria-label="t('tasks.addToBlock', { block: sec.label })"
            @click="addTo(sec.key as Prayer)"
          >
            <Plus class="size-4" />
          </button>
        </div>

        <TransitionGroup tag="ul" name="list" class="relative space-y-1.5" :class="sec.label ? 'border-l-2 border-line ml-3 pl-2' : ''">
          <li
            v-for="task in sec.items"
            :key="task.id"
            class="group flex items-center gap-3 rounded-xl px-2 py-2 transition-colors hover:bg-surface-2/70"
          >
            <button
              class="grid size-6 shrink-0 place-items-center rounded-lg border-2 transition-all"
              :class="task.done ? 'border-primary bg-primary text-on-primary' : 'border-line hover:border-primary'"
              :aria-pressed="task.done"
              :aria-label="task.done ? t('tasks.markUndone') : t('tasks.markDone')"
              @click="toggle(task)"
            >
              <Check v-if="task.done" class="animate-pop size-4" :stroke-width="3" />
            </button>

            <div class="min-w-0 flex-1">
              <input
                v-if="editingId === task.id"
                ref="editInput"
                v-model="editText"
                class="field py-1! text-base"
                maxlength="200"
                @keydown.enter.prevent="saveEdit(task)"
                @keydown.esc="editingId = null"
                @blur="saveEdit(task)"
              />
              <button
                v-else
                class="block w-full truncate text-left transition-colors"
                :class="task.done ? 'text-muted line-through' : ''"
                :title="t('tasks.clickToEdit')"
                @click="startEdit(task)"
              >
                {{ task.title }}
              </button>
            </div>

            <span
              v-if="task.time"
              class="shrink-0 rounded-md bg-surface-2 px-1.5 py-0.5 text-xs font-semibold tabular-nums text-muted"
            >
              {{ task.time }}
            </span>
            <span
              v-else-if="task.slot && !prayerDay"
              class="shrink-0 rounded-md bg-surface-2 px-1.5 py-0.5 text-xs font-semibold text-muted"
            >
              {{ afterLabel(task.slot) }}
            </span>

            <div class="flex shrink-0 items-center">
              <button
                class="icon-btn size-8!"
                :class="task.important ? 'text-accent!' : 'opacity-60 sm:opacity-0 sm:group-hover:opacity-100'"
                :aria-label="task.important ? t('tasks.unimportant') : t('tasks.importantShort')"
                @click="patch(task, { important: !task.important })"
              >
                <Star class="size-4" :fill="task.important ? 'currentColor' : 'none'" />
              </button>
              <button
                v-if="!task.done"
                class="icon-btn size-8! opacity-60 sm:opacity-0 sm:group-hover:opacity-100"
                :aria-label="t('tasks.toTomorrow')"
                :title="t('tasks.toTomorrow')"
                @click="moveTomorrow(task)"
              >
                <ArrowRight class="size-4" />
              </button>
              <button
                class="icon-btn size-8! opacity-60 hover:text-danger! sm:opacity-0 sm:group-hover:opacity-100"
                :aria-label="t('tasks.delete')"
                @click="remove(task)"
              >
                <Trash2 class="size-4" />
              </button>
            </div>
          </li>
        </TransitionGroup>
      </div>
    </div>
  </section>
</template>
