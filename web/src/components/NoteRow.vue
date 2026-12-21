<script setup lang="ts">
/** Qoralama ro'yxat ko'rinishi: bitta qator — rang chizig'i, sarlavha, qisqa matn, ro'yxat holati, sana */
import { Pin } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { NoteSummary } from '@/api/types'
import { formatUpdated, noteTint } from '@/lib/notes'

const props = defineProps<{ note: NoteSummary }>()
const emit = defineEmits<{ pin: [] }>()
const { t } = useI18n()

const tint = computed(() => noteTint(props.note.color))
const snippet = computed(() => props.note.preview.replace(/\s*\n+\s*/g, ' · ').trim())
const progress = computed(() =>
  props.note.checks_total ? Math.round((props.note.checks_done / props.note.checks_total) * 100) : 0,
)
</script>

<template>
  <RouterLink :to="`/notes/${note.id}`" class="note-row group" :style="{ '--c': tint ?? 'var(--line)' }">
    <span class="bar" aria-hidden="true" />
    <span class="min-w-0 flex-1">
      <span class="flex items-center gap-2">
        <span class="truncate font-bold" :class="note.title ? '' : 'text-muted'">{{ note.title || t('notes.untitled') }}</span>
      </span>
      <span class="mt-0.5 block truncate text-sm text-muted">
        <template v-if="snippet">{{ snippet }}</template>
        <i v-else-if="!note.checks_total">{{ t('notes.noText') }}</i>
      </span>
    </span>

    <span v-if="note.checks_total" class="checks" :title="`${note.checks_done}/${note.checks_total}`">
      <span class="track"><span :style="{ width: `${progress}%` }" /></span>
      <span class="tabular-nums">{{ note.checks_done }}/{{ note.checks_total }}</span>
    </span>

    <span class="date">{{ formatUpdated(note.updated_at) }}</span>

    <button
      class="pin"
      :class="note.pinned ? 'is-pinned' : ''"
      :aria-label="note.pinned ? t('notes.unpin') : t('notes.pin')"
      :title="note.pinned ? t('notes.unpin') : t('notes.pin')"
      @click.prevent.stop="emit('pin')"
    >
      <Pin class="size-4" :fill="note.pinned ? 'currentColor' : 'none'" />
    </button>
  </RouterLink>
</template>

<style scoped>
.note-row {
  position: relative;
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.8rem 0.75rem 0.8rem 1.35rem;
  transition: background-color 0.2s;
}
.note-row:hover {
  background: color-mix(in oklab, var(--c) 9%, var(--surface));
}
.bar {
  position: absolute;
  left: 0.55rem;
  top: 0.7rem;
  bottom: 0.7rem;
  width: 4px;
  border-radius: 9999px;
  background: var(--c);
}
.checks {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
  font-size: 12px;
  font-weight: 700;
  color: var(--muted);
}
.track {
  width: 3.5rem;
  height: 5px;
  border-radius: 9999px;
  background: var(--surface-2);
  overflow: hidden;
}
.track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: color-mix(in oklab, var(--c) 80%, var(--primary));
}
.date {
  flex-shrink: 0;
  width: 7.5rem;
  text-align: right;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
}
.pin {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2rem;
  height: 2rem;
  border-radius: 0.6rem;
  color: var(--muted);
  opacity: 0;
  transition: opacity 0.2s, background-color 0.2s;
}
.group:hover .pin,
.pin:focus-visible,
.pin.is-pinned {
  opacity: 1;
}
.pin.is-pinned {
  color: var(--accent-ink);
}
.pin:hover {
  background: var(--surface-2);
}
@media (max-width: 639px) {
  .date {
    display: none;
  }
  .track {
    display: none;
  }
  .pin {
    opacity: 0.6;
  }
}
</style>
