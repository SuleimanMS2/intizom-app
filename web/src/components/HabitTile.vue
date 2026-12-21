<script setup lang="ts">
/**
 * Bugun sahifasidagi ixcham odat plitkasi (kartalar ko'rinishi).
 * Butun plitka bosilganda bajarildi/bekor; tahrirlash — burchakdagi qalam.
 * Bajarilganda plitka pastdan odat rangi bilan to'ladi.
 */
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
  <div
    role="button"
    tabindex="0"
    class="tile group"
    :class="{ done: habit.done, 'is-disabled': disabled }"
    :style="{ '--c': color }"
    :aria-pressed="habit.done"
    :aria-disabled="disabled"
    :aria-label="habit.done ? t('habit.markUndone', { name: habit.name }) : t('habit.markDone', { name: habit.name })"
    :title="disabled ? t('habit.future') : hint || undefined"
    @click="toggle"
    @keydown.enter.prevent="toggle"
    @keydown.space.prevent="toggle"
  >
    <span class="fill" aria-hidden="true" />

    <div class="relative flex items-start justify-between gap-2">
      <span class="badge" aria-hidden="true">
        <Check v-if="habit.done" class="animate-pop size-5" :stroke-width="3" />
        <span v-else class="text-xl leading-none">{{ habit.icon }}</span>
      </span>
      <span v-if="habit.current_streak > 0" class="streak" :title="t('habit.streak', { n: habit.current_streak })">
        <Flame class="size-3.5" />{{ habit.current_streak }}
      </span>
    </div>

    <p class="relative mt-2.5 line-clamp-2 text-[15px] font-bold leading-snug">{{ habit.name }}</p>
    <p v-if="hint" class="relative mt-0.5 truncate text-xs text-muted">{{ hint }}</p>

    <button
      class="edit"
      :aria-label="t('habit.edit', { name: habit.name })"
      :title="t('habit.editShort')"
      @click.stop="emit('edit')"
      @keydown.enter.stop
      @keydown.space.stop
    >
      <Pencil class="size-3.5" />
    </button>
  </div>
</template>

<style scoped>
.tile {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 7.25rem;
  padding: 0.85rem 0.9rem 0.8rem;
  overflow: hidden;
  border-radius: 1.15rem;
  border: 1px solid var(--line);
  background: var(--surface);
  cursor: pointer;
  user-select: none;
  transition: transform 0.2s ease, border-color 0.25s, box-shadow 0.25s;
}
.tile:hover {
  border-color: color-mix(in oklab, var(--c) 45%, var(--line));
  box-shadow: var(--shadow-sm);
}
.tile:active {
  transform: scale(0.97);
}
.tile.is-disabled {
  cursor: not-allowed;
}
/* Bajarilganda pastdan to'ladigan rang */
.fill {
  position: absolute;
  inset: 0;
  background: color-mix(in oklab, var(--c) 16%, var(--surface));
  transform: translateY(101%);
  transition: transform 0.45s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.done .fill {
  transform: translateY(0);
}
.done {
  border-color: transparent;
}
.done p:first-of-type {
  text-decoration: line-through;
  text-decoration-color: color-mix(in oklab, var(--c) 60%, transparent);
  text-decoration-thickness: 2px;
  color: var(--muted);
}
.badge {
  display: grid;
  place-items: center;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 9999px;
  border: 2px solid color-mix(in oklab, var(--c) 55%, var(--line));
  background: var(--surface);
  transition: background-color 0.2s, border-color 0.2s, transform 0.2s;
}
.tile:hover .badge {
  transform: scale(1.06);
}
.done .badge {
  background: var(--c);
  border-color: transparent;
  color: #fff;
}
.streak {
  display: inline-flex;
  align-items: center;
  gap: 0.15rem;
  padding: 0.15rem 0.5rem;
  border-radius: 9999px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 12px;
  font-weight: 700;
}
.edit {
  position: absolute;
  right: 0.45rem;
  bottom: 0.45rem;
  display: grid;
  place-items: center;
  width: 1.9rem;
  height: 1.9rem;
  border-radius: 0.6rem;
  color: var(--muted);
  opacity: 0;
  transition: opacity 0.2s, background-color 0.2s;
}
.tile:hover .edit,
.edit:focus-visible {
  opacity: 1;
}
.edit:hover {
  background: var(--surface-2);
  color: var(--ink);
}
@media (hover: none) {
  .edit {
    opacity: 0.6;
  }
}
</style>
