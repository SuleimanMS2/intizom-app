<script setup lang="ts">
import {
  Archive,
  ArchiveRestore,
  ArrowLeft,
  Check,
  CircleAlert,
  EllipsisVertical,
  LoaderCircle,
  Palette,
  Pin,
  Trash2,
  Type,
} from '@lucide/vue'
import Color from '@tiptap/extension-color'
import Highlight from '@tiptap/extension-highlight'
import Placeholder from '@tiptap/extension-placeholder'
import TaskItem from '@tiptap/extension-task-item'
import TaskList from '@tiptap/extension-task-list'
import TextAlign from '@tiptap/extension-text-align'
import TextStyle from '@tiptap/extension-text-style'
import UnderlineExt from '@tiptap/extension-underline'
import StarterKit from '@tiptap/starter-kit'
import { EditorContent, useEditor } from '@tiptap/vue-3'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRouter } from 'vue-router'
import { api, errorMessage } from '@/api/client'
import type { Note, NoteColor, NoteFont, NoteSize } from '@/api/types'
import NoteToolbar from '@/components/NoteToolbar.vue'
import { countChecks, FONT_SIZES, FONT_STACKS, formatUpdated, NOTE_COLORS, noteTint, parseDoc } from '@/lib/notes'
import { useUi } from '@/stores/ui'

const props = defineProps<{ id: string }>()
const router = useRouter()
const ui = useUi()
const { t } = useI18n()

const note = ref<Note | null>(null)
const title = ref('')
const status = ref<'idle' | 'saving' | 'saved' | 'error'>('idle')
const menu = ref<'color' | 'font' | 'more' | null>(null)
const confirmDelete = ref(false)
const header = ref<HTMLElement | null>(null)
const titleInput = ref<HTMLTextAreaElement | null>(null)
let dirty = false
let timer = 0
let saving: Promise<void> | null = null
let removed = false

const editor = useEditor({
  extensions: [
    StarterKit.configure({ heading: { levels: [1, 2, 3] } }),
    UnderlineExt,
    TextStyle,
    Color,
    Highlight.configure({ multicolor: true }),
    TaskList,
    TaskItem.configure({
      nested: true,
      a11y: {
        checkboxLabel: (node, checked) => {
          const action = checked ? t('tasks.markUndone') : t('tasks.markDone')
          return node.textContent ? `${node.textContent}: ${action}` : action
        },
      },
    }),
    TextAlign.configure({ types: ['heading', 'paragraph'] }),
    Placeholder.configure({ placeholder: () => t('notes.placeholder') }),
  ],
  editorProps: { attributes: { class: 'note-content', spellcheck: 'true' } },
  onUpdate: () => schedule(),
})

const tint = computed(() => (note.value ? noteTint(note.value.color) : null))

// ---------- Saqlash ----------

function schedule() {
  dirty = true
  status.value = 'idle'
  window.clearTimeout(timer)
  timer = window.setTimeout(() => void save(), 700)
}

async function save(): Promise<void> {
  window.clearTimeout(timer)
  if (saving) await saving
  if (!dirty || !note.value || !editor.value || removed) return
  dirty = false
  const doc = editor.value.getJSON()
  const checks = countChecks(doc)
  status.value = 'saving'
  saving = (async () => {
    try {
      const saved = await api<Note>(`/notes/${note.value!.id}`, {
        method: 'PATCH',
        body: {
          title: title.value.trim(),
          content: JSON.stringify(doc),
          content_text: editor.value!.getText({ blockSeparator: '\n' }).replace(/\n{2,}/g, '\n').trim(),
          checks_total: checks.total,
          checks_done: checks.done,
        },
      })
      if (note.value) note.value = { ...note.value, updated_at: saved.updated_at }
      status.value = dirty ? 'idle' : 'saved'
    } catch {
      dirty = true
      status.value = 'error'
      window.clearTimeout(timer)
      timer = window.setTimeout(() => void save(), 3000)
    }
  })()
  await saving
  saving = null
}

/** Qayd sozlamalari (rang, shrift, qadash, arxiv) — darhol saqlanadi */
async function patchMeta(body: Partial<Pick<Note, 'color' | 'font' | 'font_size' | 'pinned' | 'archived'>>) {
  if (!note.value) return
  const before = { ...note.value }
  note.value = { ...note.value, ...body }
  try {
    await api<Note>(`/notes/${note.value.id}`, { method: 'PATCH', body })
  } catch (e) {
    note.value = before
    ui.toast(errorMessage(e), 'error')
  }
}

const isEmpty = () =>
  !title.value.trim() && !!editor.value && !editor.value.getText().trim() && countChecks(editor.value.getJSON()).total <= 1

async function finish() {
  await save()
  // Hech narsa yozilmagan qayd saqlanib qolmasin
  if (note.value && !removed && isEmpty()) {
    removed = true
    await api(`/notes/${note.value.id}`, { method: 'DELETE' }).catch(() => {})
  }
}

onBeforeRouteLeave(async () => {
  await finish()
})

function onHide() {
  if (document.visibilityState === 'hidden') void save()
}

// ---------- Yuklash ----------

async function load() {
  try {
    const n = await api<Note>(`/notes/${props.id}`)
    note.value = n
    title.value = n.title
    editor.value?.commands.setContent(parseDoc(n.content), false)
    dirty = false
    status.value = 'saved'
    await nextTick()
    autosize()
    // Yangi qayd: sarlavha bo'sh bo'lsa sarlavhaga, aks holda matn oxiriga
    if (!n.title) titleInput.value?.focus()
    else if (!n.content_text) editor.value?.commands.focus('end')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
    removed = true
    router.replace({ name: 'notes' })
  }
}

watch(editor, (ed) => {
  if (ed && note.value) ed.commands.setContent(parseDoc(note.value.content), false)
})

function autosize() {
  const el = titleInput.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${el.scrollHeight}px`
}

function onTitle() {
  autosize()
  schedule()
}

function titleEnter(e: KeyboardEvent) {
  e.preventDefault()
  editor.value?.commands.focus('start')
}

// ---------- Menyular ----------

function onDocClick(e: MouseEvent) {
  if (menu.value && header.value && !header.value.contains(e.target as Node)) {
    menu.value = null
    confirmDelete.value = false
  }
}

async function toggleArchive() {
  if (!note.value) return
  const archived = !note.value.archived
  await save()
  await patchMeta({ archived })
  ui.toast(archived ? t('notes.archived') : t('notes.unarchived'), 'info')
  menu.value = null
  if (archived) router.push({ name: 'notes' })
}

async function remove() {
  if (!confirmDelete.value) {
    confirmDelete.value = true
    return
  }
  if (!note.value) return
  removed = true
  window.clearTimeout(timer)
  try {
    await api(`/notes/${note.value.id}`, { method: 'DELETE' })
    ui.toast(t('notes.deleted'), 'info')
    router.replace({ name: 'notes' })
  } catch (e) {
    removed = false
    ui.toast(errorMessage(e), 'error')
  }
}

const fonts = computed<{ key: NoteFont; label: string }[]>(() => [
  { key: 'sans', label: t('notes.fontSans') },
  { key: 'serif', label: t('notes.fontSerif') },
  { key: 'mono', label: t('notes.fontMono') },
])
const sizes = computed<{ key: NoteSize; label: string }[]>(() => [
  { key: 'sm', label: t('notes.sizeSm') },
  { key: 'md', label: t('notes.sizeMd') },
  { key: 'lg', label: t('notes.sizeLg') },
])

function colorLabel(c: NoteColor) {
  return c === 'default' ? t('notes.colorDefault') : t(`colors.${c}`)
}

onMounted(() => {
  load()
  document.addEventListener('mousedown', onDocClick)
  document.addEventListener('visibilitychange', onHide)
})
onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onDocClick)
  document.removeEventListener('visibilitychange', onHide)
  window.clearTimeout(timer)
})
</script>

<template>
  <div class="space-y-3">
    <!-- Yuqori panel -->
    <header ref="header" class="flex items-center gap-1">
      <RouterLink :to="{ name: 'notes' }" class="icon-btn -ml-2" :aria-label="t('notes.back')" :title="t('notes.back')">
        <ArrowLeft class="size-5" />
      </RouterLink>

      <span class="ml-1 flex min-w-0 items-center gap-1.5 text-xs font-semibold text-muted" aria-live="polite">
        <template v-if="status === 'saving'"><LoaderCircle class="size-3.5 animate-spin" />{{ t('notes.saving') }}</template>
        <template v-else-if="status === 'saved'"><Check class="size-3.5 text-primary" />{{ t('notes.saved') }}</template>
        <template v-else-if="status === 'error'"><CircleAlert class="size-3.5 text-danger" />{{ t('notes.saveError') }}</template>
      </span>

      <div v-if="note" class="ml-auto flex items-center gap-0.5">
        <button
          class="icon-btn"
          :class="note.pinned ? 'text-accent-ink!' : ''"
          :aria-pressed="note.pinned"
          :aria-label="note.pinned ? t('notes.unpin') : t('notes.pin')"
          :title="note.pinned ? t('notes.unpin') : t('notes.pin')"
          @click="patchMeta({ pinned: !note.pinned })"
        >
          <Pin class="size-5" :fill="note.pinned ? 'currentColor' : 'none'" />
        </button>

        <!-- Qayd rangi -->
        <div class="relative">
          <button class="icon-btn" :aria-label="t('notes.color')" :title="t('notes.color')" :aria-expanded="menu === 'color'" @click="menu = menu === 'color' ? null : 'color'">
            <Palette class="size-5" />
          </button>
          <div v-if="menu === 'color'" class="menu-pop w-56">
            <p class="mb-2 text-xs font-bold text-muted">{{ t('notes.color') }}</p>
            <div class="grid grid-cols-4 gap-2">
              <button
                v-for="c in NOTE_COLORS"
                :key="c"
                class="grid aspect-square place-items-center rounded-full border transition hover:scale-110"
                :class="c === 'default' ? 'border-line bg-surface' : 'tint-solid border-transparent text-white'"
                :style="{ '--c': noteTint(c) ?? undefined }"
                :aria-label="colorLabel(c)"
                :title="colorLabel(c)"
                :aria-pressed="note.color === c"
                @click="patchMeta({ color: c })"
              >
                <Check v-if="note.color === c" class="size-4" :class="c === 'default' ? 'text-ink' : ''" :stroke-width="3" />
              </button>
            </div>
          </div>
        </div>

        <!-- Shrift va o'lcham -->
        <div class="relative">
          <button class="icon-btn" :aria-label="t('notes.font')" :title="t('notes.font')" :aria-expanded="menu === 'font'" @click="menu = menu === 'font' ? null : 'font'">
            <Type class="size-5" />
          </button>
          <div v-if="menu === 'font'" class="menu-pop w-60">
            <p class="mb-2 text-xs font-bold text-muted">{{ t('notes.font') }}</p>
            <div class="grid grid-cols-3 gap-1.5">
              <button
                v-for="f in fonts"
                :key="f.key"
                class="rounded-xl border px-2 py-2 text-center transition"
                :class="note.font === f.key ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line hover:bg-surface-2'"
                :style="{ fontFamily: FONT_STACKS[f.key] }"
                @click="patchMeta({ font: f.key })"
              >
                <span class="block text-lg font-semibold leading-none">Aa</span>
                <span class="mt-1 block text-[11px]">{{ f.label }}</span>
              </button>
            </div>
            <p class="mb-2 mt-3 text-xs font-bold text-muted">{{ t('notes.size') }}</p>
            <div class="grid grid-cols-3 gap-1.5">
              <button
                v-for="s in sizes"
                :key="s.key"
                class="rounded-xl border px-2 py-1.5 text-xs font-semibold transition"
                :class="note.font_size === s.key ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line hover:bg-surface-2'"
                @click="patchMeta({ font_size: s.key })"
              >
                {{ s.label }}
              </button>
            </div>
          </div>
        </div>

        <!-- Ko'proq -->
        <div class="relative">
          <button class="icon-btn -mr-2" :aria-label="t('notes.more')" :title="t('notes.more')" :aria-expanded="menu === 'more'" @click="menu = menu === 'more' ? null : 'more'; confirmDelete = false">
            <EllipsisVertical class="size-5" />
          </button>
          <div v-if="menu === 'more'" class="menu-pop right-0 left-auto! w-56 translate-x-0! p-1.5!">
            <button class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition hover:bg-surface-2" @click="toggleArchive">
              <ArchiveRestore v-if="note.archived" class="size-4" />
              <Archive v-else class="size-4" />
              {{ note.archived ? t('notes.unarchive') : t('notes.toArchive') }}
            </button>
            <button
              class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition"
              :class="confirmDelete ? 'bg-danger text-white' : 'text-danger hover:bg-danger-soft'"
              @click="remove"
            >
              <Trash2 class="size-4" />
              {{ confirmDelete ? t('notes.confirmDelete') : t('notes.delete') }}
            </button>
          </div>
        </div>
      </div>
    </header>

    <div v-if="!note" class="h-96 animate-pulse rounded-[1.25rem] bg-surface-2" />

    <!-- Qayd -->
    <article
      v-show="note"
      class="rounded-[1.25rem] border transition-colors duration-300"
      :class="tint ? 'tint-soft border-transparent' : 'border-line bg-surface shadow-soft'"
      :style="{ '--c': tint ?? undefined, fontFamily: note ? FONT_STACKS[note.font] : undefined }"
    >
      <!-- Formatlash paneli: varaqni aylantirganda tepada qoladi -->
      <div
        class="sticky top-0 z-10 rounded-t-[1.25rem] border-b px-2 py-1.5 backdrop-blur-md"
        :class="tint ? 'tint-soft border-black/5 dark:border-white/10' : 'border-line bg-surface/90'"
        :style="{ fontFamily: FONT_STACKS.sans }"
      >
        <NoteToolbar v-if="editor" :editor="editor" />
      </div>

      <div class="px-4 pb-10 pt-4 sm:px-7 sm:pt-6">
        <textarea
          ref="titleInput"
          v-model="title"
          rows="1"
          maxlength="200"
          class="block w-full resize-none overflow-hidden bg-transparent text-2xl font-extrabold leading-tight tracking-tight outline-none placeholder:text-muted/60 sm:text-3xl"
          :placeholder="t('notes.titlePh')"
          :aria-label="t('notes.titlePh')"
          @input="onTitle"
          @keydown.enter="titleEnter"
        />
        <p v-if="note" class="mt-1.5 text-xs font-medium text-muted">{{ t('notes.edited', { d: formatUpdated(note.updated_at) }) }}</p>

        <EditorContent
          :editor="editor"
          class="mt-4"
          :style="{ fontSize: note ? FONT_SIZES[note.font_size] : undefined }"
        />
      </div>
    </article>
  </div>
</template>

<style scoped>
.menu-pop {
  position: absolute;
  top: calc(100% + 6px);
  right: -0.5rem;
  z-index: 30;
  padding: 0.75rem;
  border-radius: 1rem;
  border: 1px solid var(--line);
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  font-family: var(--font-sans);
}
</style>
