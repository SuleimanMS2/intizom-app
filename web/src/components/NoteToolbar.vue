<script setup lang="ts">
import {
  AlignCenter,
  AlignLeft,
  AlignRight,
  Baseline,
  Bold,
  Heading1,
  Heading2,
  Heading3,
  Highlighter,
  Italic,
  List,
  ListOrdered,
  ListTodo,
  Minus,
  Pilcrow,
  Quote,
  Redo2,
  RemoveFormatting,
  Strikethrough,
  Underline,
  Undo2,
  X,
} from '@lucide/vue'
import type { Editor } from '@tiptap/vue-3'
import { computed, onBeforeUnmount, onMounted, ref, type Component } from 'vue'
import { useI18n } from 'vue-i18n'
import { HIGHLIGHTS, TEXT_COLORS } from '@/lib/notes'

const props = defineProps<{ editor: Editor }>()
const { t } = useI18n()

const menu = ref<'color' | 'highlight' | null>(null)
const root = ref<HTMLElement | null>(null)

function onDocClick(e: MouseEvent) {
  if (menu.value && root.value && !root.value.contains(e.target as Node)) menu.value = null
}
onMounted(() => document.addEventListener('mousedown', onDocClick))
onBeforeUnmount(() => document.removeEventListener('mousedown', onDocClick))

const chain = () => props.editor.chain().focus()

interface Btn {
  key: string
  icon: Component
  label: string
  active?: () => boolean
  run: () => void
  disabled?: () => boolean
}

const groups = computed<Btn[][]>(() => [
  [
    { key: 'undo', icon: Undo2, label: t('notes.tb.undo'), run: () => chain().undo().run(), disabled: () => !props.editor.can().undo() },
    { key: 'redo', icon: Redo2, label: t('notes.tb.redo'), run: () => chain().redo().run(), disabled: () => !props.editor.can().redo() },
  ],
  [
    { key: 'p', icon: Pilcrow, label: t('notes.tb.paragraph'), active: () => props.editor.isActive('paragraph'), run: () => chain().setParagraph().run() },
    { key: 'h1', icon: Heading1, label: t('notes.tb.h1'), active: () => props.editor.isActive('heading', { level: 1 }), run: () => chain().toggleHeading({ level: 1 }).run() },
    { key: 'h2', icon: Heading2, label: t('notes.tb.h2'), active: () => props.editor.isActive('heading', { level: 2 }), run: () => chain().toggleHeading({ level: 2 }).run() },
    { key: 'h3', icon: Heading3, label: t('notes.tb.h3'), active: () => props.editor.isActive('heading', { level: 3 }), run: () => chain().toggleHeading({ level: 3 }).run() },
  ],
  [
    { key: 'b', icon: Bold, label: t('notes.tb.bold'), active: () => props.editor.isActive('bold'), run: () => chain().toggleBold().run() },
    { key: 'i', icon: Italic, label: t('notes.tb.italic'), active: () => props.editor.isActive('italic'), run: () => chain().toggleItalic().run() },
    { key: 'u', icon: Underline, label: t('notes.tb.underline'), active: () => props.editor.isActive('underline'), run: () => chain().toggleUnderline().run() },
    { key: 's', icon: Strikethrough, label: t('notes.tb.strike'), active: () => props.editor.isActive('strike'), run: () => chain().toggleStrike().run() },
  ],
  [
    { key: 'check', icon: ListTodo, label: t('notes.tb.checklist'), active: () => props.editor.isActive('taskList'), run: () => chain().toggleTaskList().run() },
    { key: 'ul', icon: List, label: t('notes.tb.bullet'), active: () => props.editor.isActive('bulletList'), run: () => chain().toggleBulletList().run() },
    { key: 'ol', icon: ListOrdered, label: t('notes.tb.ordered'), active: () => props.editor.isActive('orderedList'), run: () => chain().toggleOrderedList().run() },
    { key: 'quote', icon: Quote, label: t('notes.tb.quote'), active: () => props.editor.isActive('blockquote'), run: () => chain().toggleBlockquote().run() },
  ],
  [
    { key: 'left', icon: AlignLeft, label: t('notes.tb.alignLeft'), active: () => props.editor.isActive({ textAlign: 'left' }), run: () => chain().setTextAlign('left').run() },
    { key: 'center', icon: AlignCenter, label: t('notes.tb.alignCenter'), active: () => props.editor.isActive({ textAlign: 'center' }), run: () => chain().setTextAlign('center').run() },
    { key: 'right', icon: AlignRight, label: t('notes.tb.alignRight'), active: () => props.editor.isActive({ textAlign: 'right' }), run: () => chain().setTextAlign('right').run() },
  ],
  [
    { key: 'hr', icon: Minus, label: t('notes.tb.hr'), run: () => chain().setHorizontalRule().run() },
    { key: 'clear', icon: RemoveFormatting, label: t('notes.tb.clear'), run: () => chain().unsetAllMarks().clearNodes().run() },
  ],
])

const currentColor = computed(() => (props.editor.getAttributes('textStyle').color as string | undefined) ?? null)

function setColor(c: string | null) {
  if (c) chain().setColor(c).run()
  else chain().unsetColor().run()
  menu.value = null
}
function setHighlight(c: string | null) {
  if (c) chain().setHighlight({ color: c }).run()
  else chain().unsetHighlight().run()
  menu.value = null
}
</script>

<template>
  <div ref="root" class="flex flex-wrap items-center gap-x-1 gap-y-1" role="toolbar" :aria-label="t('notes.more')">
    <template v-for="(group, gi) in groups" :key="gi">
      <span v-if="gi" class="mx-0.5 h-5 w-px bg-line" aria-hidden="true" />
      <button
        v-for="b in group"
        :key="b.key"
        type="button"
        class="tb-btn"
        :class="b.active?.() ? 'tb-active' : ''"
        :aria-label="b.label"
        :title="b.label"
        :aria-pressed="b.active ? b.active() : undefined"
        :disabled="b.disabled?.()"
        @mousedown.prevent
        @click="b.run()"
      >
        <component :is="b.icon" class="size-[18px]" />
      </button>

      <!-- Rang tugmalari matn bezaklaridan keyin -->
      <template v-if="gi === 2">
        <div class="relative">
          <button
            type="button"
            class="tb-btn"
            :aria-label="t('notes.tb.textColor')"
            :title="t('notes.tb.textColor')"
            :aria-expanded="menu === 'color'"
            @mousedown.prevent
            @click="menu = menu === 'color' ? null : 'color'"
          >
            <span class="relative">
              <Baseline class="size-[18px]" />
              <span class="absolute -bottom-0.5 left-0.5 right-0.5 h-1 rounded-full" :style="{ background: currentColor ?? 'currentColor' }" />
            </span>
          </button>
          <div v-if="menu === 'color'" class="tb-pop">
            <button
              v-for="c in TEXT_COLORS"
              :key="c"
              type="button"
              class="size-7 rounded-full transition hover:scale-110"
              :class="currentColor === c ? 'ring-2 ring-ink/40 ring-offset-2 ring-offset-surface' : ''"
              :style="{ background: c }"
              :aria-label="c"
              @mousedown.prevent
              @click="setColor(c)"
            />
            <button type="button" class="tb-btn size-7!" :aria-label="t('notes.tb.noColor')" :title="t('notes.tb.noColor')" @mousedown.prevent @click="setColor(null)">
              <X class="size-4" />
            </button>
          </div>
        </div>
        <div class="relative">
          <button
            type="button"
            class="tb-btn"
            :class="editor.isActive('highlight') ? 'tb-active' : ''"
            :aria-label="t('notes.tb.highlight')"
            :title="t('notes.tb.highlight')"
            :aria-expanded="menu === 'highlight'"
            @mousedown.prevent
            @click="menu = menu === 'highlight' ? null : 'highlight'"
          >
            <Highlighter class="size-[18px]" />
          </button>
          <div v-if="menu === 'highlight'" class="tb-pop">
            <button
              v-for="c in HIGHLIGHTS"
              :key="c"
              type="button"
              class="size-7 rounded-full border border-line transition hover:scale-110"
              :style="{ background: c }"
              :aria-label="c"
              @mousedown.prevent
              @click="setHighlight(c)"
            />
            <button type="button" class="tb-btn size-7!" :aria-label="t('notes.tb.noColor')" :title="t('notes.tb.noColor')" @mousedown.prevent @click="setHighlight(null)">
              <X class="size-4" />
            </button>
          </div>
        </div>
      </template>
    </template>
  </div>
</template>

<style scoped>
.tb-btn {
  display: inline-grid;
  place-items: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: 0.65rem;
  color: var(--muted);
  transition: background-color 0.15s, color 0.15s;
}
.tb-btn:hover:not(:disabled) {
  background: color-mix(in oklab, var(--ink) 8%, transparent);
  color: var(--ink);
}
.tb-btn:disabled {
  opacity: 0.35;
  cursor: default;
}
.tb-active {
  background: var(--primary-soft);
  color: var(--primary-strong);
}
.tb-pop {
  position: absolute;
  top: calc(100% + 6px);
  left: 50%;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.5rem;
  border-radius: 0.9rem;
  border: 1px solid var(--line);
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  transform: translateX(-50%);
}
</style>
