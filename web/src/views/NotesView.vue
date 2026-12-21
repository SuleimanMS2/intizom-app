<script setup lang="ts">
import { Plus, Search, X } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api, errorMessage } from '@/api/client'
import type { Note, NoteColor, NoteSummary } from '@/api/types'
import BaseModal from '@/components/BaseModal.vue'
import NoteCard from '@/components/NoteCard.vue'
import NoteRow from '@/components/NoteRow.vue'
import ViewSwitch from '@/components/ViewSwitch.vue'
import { useViewMode } from '@/composables/useViewMode'
import { locale as currentLocale } from '@/i18n'
import { NOTE_TEMPLATE_TITLES, type NoteTemplateKey } from '@/i18n/content'
import { bulletDoc, checklistDoc, EMPTY_DOC, NOTE_COLORS, noteTint } from '@/lib/notes'
import { useUi } from '@/stores/ui'

const ui = useUi()
const router = useRouter()
const { t } = useI18n()

type Filter = 'all' | 'lists' | 'archive'

const notes = ref<NoteSummary[]>([])
const loading = ref(true)
const q = ref('')
const filter = ref<Filter>('all')
const color = ref<NoteColor | null>(null)
const pickerOpen = ref(false)
const creating = ref(false)
let seq = 0
let debounce = 0

const pinned = computed(() => notes.value.filter((n) => n.pinned))
const others = computed(() => notes.value.filter((n) => !n.pinned))
// Kartalar yoki ixcham ro'yxat; keng ekranda butun kenglik
const { view, stage, morphing, setView } = useViewMode('notes')
ui.wide = true
onBeforeUnmount(() => (ui.wide = false))
const sections = computed(() =>
  [
    { key: 'pinned', title: pinned.value.length ? `📌 ${t('notes.pinned')}` : '', items: pinned.value },
    { key: 'others', title: pinned.value.length ? t('notes.others') : '', items: others.value },
  ].filter((s) => s.items.length),
)
const morphAttrs = (n: NoteSummary) => ({
  'data-morph': `n${n.id}`,
  'data-morph-label': n.title || t('notes.untitled'),
  'data-morph-icon': n.pinned ? '📌' : n.checks_total ? '☑' : '',
  'data-morph-color': noteTint(n.color) ?? 'var(--muted)',
})
const filtered = computed(() => !!q.value.trim() || !!color.value || filter.value === 'lists')

async function load() {
  const my = ++seq
  try {
    const list = await api<NoteSummary[]>('/notes', {
      query: {
        q: q.value.trim() || undefined,
        color: color.value ?? undefined,
        archived: filter.value === 'archive' || undefined,
        checklist: filter.value === 'lists' || undefined,
      },
    })
    if (my === seq) notes.value = list
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    if (my === seq) loading.value = false
  }
}

watch(q, () => {
  window.clearTimeout(debounce)
  debounce = window.setTimeout(load, 250)
})
watch([filter, color], load)
onMounted(load)

async function togglePin(n: NoteSummary) {
  const before = n.pinned
  n.pinned = !before
  try {
    await api(`/notes/${n.id}`, { method: 'PATCH', body: { pinned: !before } })
    load()
  } catch (e) {
    n.pinned = before
    ui.toast(errorMessage(e), 'error')
  }
}

const TEMPLATES: { key: NoteTemplateKey; icon: string; color: NoteColor }[] = [
  { key: 'blank', icon: '📝', color: 'default' },
  { key: 'shopping', icon: '🛒', color: 'sage' },
  { key: 'meds', icon: '💊', color: 'rose' },
  { key: 'todo', icon: '✅', color: 'sky' },
  { key: 'ideas', icon: '💡', color: 'sand' },
]

async function create(key: NoteTemplateKey) {
  if (creating.value) return
  creating.value = true
  const tpl = TEMPLATES.find((x) => x.key === key)!
  const doc = key === 'blank' ? EMPTY_DOC : key === 'ideas' ? bulletDoc() : checklistDoc()
  const isList = key === 'shopping' || key === 'meds' || key === 'todo'
  try {
    const note = await api<Note>('/notes', {
      method: 'POST',
      body: {
        title: NOTE_TEMPLATE_TITLES[currentLocale()][key],
        content: JSON.stringify(doc),
        content_text: '',
        color: tpl.color,
        checks_total: isList ? 1 : 0,
      },
    })
    pickerOpen.value = false
    router.push({ name: 'note', params: { id: note.id } })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    creating.value = false
  }
}

const filters = computed<{ key: Filter; label: string }[]>(() => [
  { key: 'all', label: t('notes.all') },
  { key: 'lists', label: t('notes.lists') },
  { key: 'archive', label: t('notes.archive') },
])
</script>

<template>
  <div class="space-y-5">
    <header class="flex items-center justify-between gap-4">
      <div class="min-w-0">
        <h1 class="text-2xl font-extrabold tracking-tight sm:text-3xl">{{ t('notes.title') }}</h1>
        <p class="mt-1 text-sm text-muted">{{ t('notes.subtitle') }}</p>
      </div>
      <button class="btn btn-primary shrink-0 max-sm:size-11 max-sm:p-0!" :aria-label="t('notes.new')" @click="pickerOpen = true">
        <Plus class="size-5" /><span class="max-sm:hidden">{{ t('notes.new') }}</span>
      </button>
    </header>

    <!-- Qidiruv -->
    <div class="relative">
      <Search class="pointer-events-none absolute left-3.5 top-1/2 size-5 -translate-y-1/2 text-muted" />
      <input
        v-model="q"
        type="search"
        class="field rounded-2xl! py-3! pl-11! pr-11!"
        :placeholder="t('notes.search')"
        :aria-label="t('notes.search')"
        maxlength="100"
      />
      <button
        v-if="q"
        class="icon-btn absolute right-1.5 top-1/2 size-9! -translate-y-1/2"
        :aria-label="t('notes.clearSearch')"
        @click="q = ''"
      >
        <X class="size-4" />
      </button>
    </div>

    <!-- Filtrlar -->
    <div class="flex flex-wrap items-center gap-x-4 gap-y-3">
      <div class="inline-flex rounded-2xl bg-surface-2 p-1" role="tablist">
        <button
          v-for="f in filters"
          :key="f.key"
          role="tab"
          :aria-selected="filter === f.key"
          class="rounded-xl px-3.5 py-1.5 text-sm font-semibold transition"
          :class="filter === f.key ? 'bg-surface text-ink shadow-soft' : 'text-muted hover:text-ink'"
          @click="filter = f.key"
        >
          {{ f.label }}
        </button>
      </div>
      <div class="flex items-center gap-1.5" role="group" :aria-label="t('notes.filterColor')">
        <button
          v-for="c in NOTE_COLORS"
          :key="c"
          class="grid size-7 place-items-center rounded-full border transition hover:scale-110"
          :class="[
            c === 'default' ? 'border-line bg-surface' : 'tint-solid border-transparent',
            color === c ? 'ring-2 ring-ink/40 ring-offset-2 ring-offset-bg' : '',
          ]"
          :style="{ '--c': noteTint(c) ?? undefined }"
          :aria-label="c === 'default' ? t('notes.colorDefault') : t(`colors.${c}`)"
          :aria-pressed="color === c"
          @click="color = color === c ? null : c"
        />
      </div>
      <ViewSwitch class="ml-auto" :model-value="view" @update:model-value="setView" />
    </div>

    <div v-if="loading" class="columns-1 gap-3 sm:columns-2 xl:columns-3">
      <div v-for="i in 6" :key="i" class="mb-3 animate-pulse break-inside-avoid rounded-[1.25rem] bg-surface-2" :class="i % 2 ? 'h-40' : 'h-28'" />
    </div>

    <!-- Bo'sh holatlar -->
    <div v-else-if="!notes.length" class="card px-6 py-10 text-center">
      <template v-if="filtered">
        <div class="text-4xl">🔍</div>
        <p class="mt-3 font-bold">{{ t('notes.notFound') }}</p>
        <p class="mt-1 text-sm text-muted">{{ t('notes.notFoundText') }}</p>
      </template>
      <template v-else-if="filter === 'archive'">
        <div class="text-4xl">📦</div>
        <p class="mt-3 font-bold">{{ t('notes.emptyArchive') }}</p>
      </template>
      <template v-else>
        <div class="text-5xl">🗒️</div>
        <p class="mt-3 text-lg font-bold">{{ t('notes.empty') }}</p>
        <p class="mx-auto mt-1 max-w-sm text-sm text-muted">{{ t('notes.emptyText') }}</p>
        <div class="mt-5 flex flex-wrap justify-center gap-2">
          <button
            v-for="tpl in TEMPLATES"
            :key="tpl.key"
            class="flex items-center gap-1.5 rounded-full border px-3.5 py-2 text-sm font-semibold transition"
            :class="tpl.color === 'default' ? 'border-line hover:bg-surface-2' : 'tint-soft border-transparent hover:tint-border'"
            :style="{ '--c': noteTint(tpl.color) ?? undefined }"
            :disabled="creating"
            @click="create(tpl.key)"
          >
            <span>{{ tpl.icon }}</span>{{ t(`notes.tpl.${tpl.key}`) }}
          </button>
        </div>
      </template>
    </div>

    <div v-else ref="stage" class="morph-stage space-y-5" :class="{ 'is-morphing': morphing }">
      <section v-for="sec in sections" :key="sec.key">
        <h2 v-if="sec.title" class="mb-2 px-1 text-xs font-bold uppercase tracking-wider text-muted">{{ sec.title }}</h2>
        <div v-if="view === 'cards'" class="columns-1 gap-3 sm:columns-2 xl:columns-3 2xl:columns-4">
          <NoteCard v-for="n in sec.items" :key="n.id" :note="n" v-bind="morphAttrs(n)" @pin="togglePin(n)" />
        </div>
        <div v-else class="card divide-y divide-line overflow-hidden">
          <NoteRow v-for="n in sec.items" :key="n.id" :note="n" v-bind="morphAttrs(n)" @pin="togglePin(n)" />
        </div>
      </section>
    </div>

    <!-- Yangi qayd: shablon tanlash -->
    <BaseModal :open="pickerOpen" :title="t('notes.chooseTemplate')" @close="pickerOpen = false">
      <div class="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
        <button
          v-for="tpl in TEMPLATES"
          :key="tpl.key"
          class="flex flex-col items-start gap-2 rounded-2xl border p-4 text-left transition hover:-translate-y-0.5 disabled:opacity-60"
          :class="tpl.color === 'default' ? 'border-line hover:bg-surface-2' : 'tint-soft border-transparent hover:tint-border'"
          :style="{ '--c': noteTint(tpl.color) ?? undefined }"
          :disabled="creating"
          @click="create(tpl.key)"
        >
          <span class="text-2xl leading-none">{{ tpl.icon }}</span>
          <span class="text-sm font-bold">{{ t(`notes.tpl.${tpl.key}`) }}</span>
        </button>
      </div>
    </BaseModal>
  </div>
</template>
