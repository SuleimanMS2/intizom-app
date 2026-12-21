<script setup lang="ts">
import { Check, Flame, Pencil } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Habit } from '@/api/types'
import { colorOf } from '@/lib/habits'

const props = defineProps<{ habit: Habit; disabled?: boolean }>()
const emit = defineEmits<{ toggle: []; edit: [] }>()
const { t } = useI18n()

const color = computed(() => colorOf(props.habit.color))
const hint = computed(() => {
  const h = props.habit
  if (!h.done && h.two_minute) return t('habit.minimum', { text: h.two_minute })
  return h.cue
})

function toggle() {
  if (!props.disabled) emit('toggle')
}
</script>

<template>
  <!-- Butun karta bosilganda bajarildi/bekor; tahrirlash — qalam tugmasi -->
  <div
    role="button"
    tabindex="0"
    class="group flex select-none items-center gap-3 rounded-2xl border p-3 transition-all duration-300 active:scale-[0.99] sm:gap-4 sm:p-4"
    :class="[
      habit.done ? 'tint-soft border-transparent' : 'border-line bg-surface hover:tint-softer',
      disabled ? 'cursor-not-allowed' : 'cursor-pointer',
    ]"
    :style="{ '--c': color }"
    :aria-pressed="habit.done"
    :aria-disabled="disabled"
    :aria-label="habit.done ? t('habit.markUndone', { name: habit.name }) : t('habit.markDone', { name: habit.name })"
    :title="disabled ? t('habit.future') : undefined"
    @click="toggle"
    @keydown.enter.prevent="toggle"
    @keydown.space.prevent="toggle"
  >
    <span
      class="relative grid size-11 shrink-0 place-items-center rounded-full border-2 transition-all duration-200"
      :class="habit.done ? 'tint-solid border-transparent text-white' : 'tint-border bg-surface group-hover:scale-105'"
      aria-hidden="true"
    >
      <Check v-if="habit.done" class="animate-pop size-6" :stroke-width="3" />
      <span v-else class="text-xl leading-none">{{ habit.icon }}</span>
    </span>

    <div class="min-w-0 flex-1">
      <div class="flex items-center gap-2">
        <span v-if="habit.done" class="text-lg leading-none">{{ habit.icon }}</span>
        <span
          class="truncate font-semibold transition-colors"
          :class="habit.done ? 'text-muted line-through decoration-2 decoration-[color:var(--c)]/50' : ''"
        >
          {{ habit.name }}
        </span>
      </div>
      <p v-if="hint" class="mt-0.5 truncate text-sm text-muted">{{ hint }}</p>
    </div>

    <div
      v-if="habit.current_streak > 0"
      class="flex shrink-0 items-center gap-1 rounded-full bg-accent-soft px-2.5 py-1 text-sm font-bold text-accent-ink"
      :title="t('habit.streak', { n: habit.current_streak })"
    >
      <Flame class="size-4" />
      {{ habit.current_streak }}
    </div>

    <button
      class="icon-btn size-9! shrink-0 opacity-60 hover:opacity-100 sm:opacity-0 sm:group-hover:opacity-100 sm:focus-visible:opacity-100"
      :aria-label="t('habit.edit', { name: habit.name })"
      :title="t('habit.editShort')"
      @click.stop="emit('edit')"
      @keydown.enter.stop
      @keydown.space.stop
    >
      <Pencil class="size-4" />
    </button>
  </div>
</template>
