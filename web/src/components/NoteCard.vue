<script setup lang="ts">
import { Pin } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { NoteSummary } from '@/api/types'
import { FONT_STACKS, formatUpdated, noteTint } from '@/lib/notes'

const props = defineProps<{ note: NoteSummary }>()
const emit = defineEmits<{ pin: [] }>()
const { t } = useI18n()

const tint = computed(() => noteTint(props.note.color))
const progress = computed(() =>
  props.note.checks_total ? Math.round((props.note.checks_done / props.note.checks_total) * 100) : 0,
)
</script>

<template>
  <RouterLink
    :to="`/notes/${note.id}`"
    class="group relative mb-3 block break-inside-avoid rounded-[1.25rem] border p-4 transition hover:-translate-y-0.5 hover:shadow-float"
    :class="tint ? 'tint-soft border-transparent' : 'border-line bg-surface shadow-soft'"
    :style="{ '--c': tint ?? undefined, fontFamily: FONT_STACKS[note.font] }"
  >
    <div class="flex items-start gap-2">
      <h3 class="min-w-0 flex-1 break-words text-[15px] font-bold leading-snug" :class="note.title ? '' : 'text-muted'">
        {{ note.title || t('notes.untitled') }}
      </h3>
      <button
        class="-mr-1.5 -mt-1 grid size-8 shrink-0 place-items-center rounded-lg transition hover:bg-black/5 dark:hover:bg-white/10"
        :class="note.pinned ? 'text-accent-ink' : 'text-muted opacity-0 group-hover:opacity-100 focus-visible:opacity-100 max-lg:opacity-60'"
        :aria-label="note.pinned ? t('notes.unpin') : t('notes.pin')"
        :title="note.pinned ? t('notes.unpin') : t('notes.pin')"
        @click.prevent.stop="emit('pin')"
      >
        <Pin class="size-4" :fill="note.pinned ? 'currentColor' : 'none'" />
      </button>
    </div>

    <p
      v-if="note.preview"
      class="mt-1.5 line-clamp-[8] whitespace-pre-line break-words text-sm leading-relaxed text-ink/80"
    >
      {{ note.preview.replace(/\n{2,}/g, '\n') }}
    </p>
    <p v-else-if="!note.checks_total" class="mt-1.5 text-sm italic text-muted">{{ t('notes.noText') }}</p>

    <div v-if="note.checks_total" class="mt-3 flex items-center gap-2">
      <div class="h-1.5 flex-1 overflow-hidden rounded-full bg-black/5 dark:bg-white/10">
        <div
          class="h-full rounded-full transition-all"
          :class="tint ? 'tint-solid' : 'bg-primary'"
          :style="{ width: `${progress}%` }"
        />
      </div>
      <span class="text-xs font-semibold tabular-nums text-muted">☑ {{ note.checks_done }}/{{ note.checks_total }}</span>
    </div>

    <p class="mt-3 text-xs font-medium text-muted">{{ formatUpdated(note.updated_at) }}</p>
  </RouterLink>
</template>
