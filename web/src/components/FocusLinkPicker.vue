<script setup lang="ts">
import { Check, CircleOff } from '@lucide/vue'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { Habit, Task } from '@/api/types'
import { todayISO } from '@/lib/date'
import { useFocus, type FocusLink } from '@/stores/focus'
import BaseModal from './BaseModal.vue'

/** "Nima ustida ishlaysiz?" — bugungi bajarilmagan odat yoki vazifani tanlash */
const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const focus = useFocus()

const habits = ref<Habit[]>([])
const tasks = ref<Task[]>([])
const loading = ref(false)
const error = ref('')

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    loading.value = true
    error.value = ''
    try {
      const today = todayISO()
      const [h, ts] = await Promise.all([
        api<Habit[]>('/habits', { query: { date: today, today } }),
        api<Task[]>('/tasks', { query: { date: today } }),
      ])
      habits.value = h.filter((x) => x.scheduled && !x.done)
      tasks.value = ts.filter((x) => !x.done)
    } catch (e) {
      error.value = errorMessage(e)
    } finally {
      loading.value = false
    }
  },
)

const isCurrent = (kind: FocusLink['kind'], id: number) => focus.link?.kind === kind && focus.link.id === id

function choose(l: FocusLink | null) {
  focus.setLink(l)
  emit('close')
}
</script>

<template>
  <BaseModal :open="open" :title="t('focus.linkTitle')" @close="emit('close')">
    <p class="text-sm text-muted">{{ t('focus.linkLead') }}</p>

    <div v-if="loading" class="mt-4 space-y-2">
      <div v-for="i in 3" :key="i" class="h-12 animate-pulse rounded-xl bg-surface-2" />
    </div>
    <p v-else-if="error" class="mt-4 text-sm text-danger">{{ error }}</p>
    <div v-else class="mt-4 space-y-4">
      <button
        class="flex w-full items-center gap-3 rounded-xl border border-line px-3 py-2.5 text-left font-semibold transition hover:bg-surface-2"
        @click="choose(null)"
      >
        <CircleOff class="size-5 text-muted" />
        <span class="flex-1">{{ t('focus.linkNone') }}</span>
        <Check v-if="!focus.link" class="size-4 text-primary" />
      </button>

      <section v-if="habits.length">
        <p class="mb-1.5 text-xs font-bold uppercase tracking-wide text-muted">{{ t('nav.habits') }}</p>
        <div class="space-y-1.5">
          <button
            v-for="h in habits"
            :key="h.id"
            class="flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-left font-semibold transition hover:bg-surface-2"
            :class="isCurrent('habit', h.id) ? 'border-primary bg-primary-soft' : 'border-line'"
            @click="choose({ kind: 'habit', id: h.id, label: h.name })"
          >
            <span class="text-lg leading-none">{{ h.icon }}</span>
            <span class="min-w-0 flex-1 truncate">{{ h.name }}</span>
            <Check v-if="isCurrent('habit', h.id)" class="size-4 text-primary" />
          </button>
        </div>
      </section>

      <section v-if="tasks.length">
        <p class="mb-1.5 text-xs font-bold uppercase tracking-wide text-muted">{{ t('focus.tasks') }}</p>
        <div class="space-y-1.5">
          <button
            v-for="x in tasks"
            :key="x.id"
            class="flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-left font-semibold transition hover:bg-surface-2"
            :class="isCurrent('task', x.id) ? 'border-primary bg-primary-soft' : 'border-line'"
            @click="choose({ kind: 'task', id: x.id, label: x.title })"
          >
            <span class="text-lg leading-none">📝</span>
            <span class="min-w-0 flex-1 truncate">{{ x.title }}</span>
            <span v-if="x.time" class="text-xs text-muted">{{ x.time.slice(0, 5) }}</span>
            <Check v-if="isCurrent('task', x.id)" class="size-4 text-primary" />
          </button>
        </div>
      </section>

      <p v-if="!habits.length && !tasks.length" class="text-center text-sm text-muted">{{ t('focus.linkEmpty') }}</p>
      <p v-if="habits.length" class="text-xs text-muted">{{ t('focus.linkHint') }}</p>
    </div>
  </BaseModal>
</template>
