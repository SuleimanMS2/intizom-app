<script setup lang="ts">
import { LoaderCircle, NotebookPen } from '@lucide/vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api, errorMessage } from '@/api/client'
import type { Note } from '@/api/types'
import { EMPTY_DOC } from '@/lib/notes'
import { useUi } from '@/stores/ui'

/** Har bir sahifada: bir bosishda bo'sh qayd ochib, muharrirga o'tadi */
const { t } = useI18n()
const router = useRouter()
const ui = useUi()
const busy = ref(false)

async function create() {
  if (busy.value) return
  busy.value = true
  try {
    const note = await api<Note>('/notes', {
      method: 'POST',
      body: { title: '', content: JSON.stringify(EMPTY_DOC), content_text: '', color: 'default', checks_total: 0 },
    })
    await router.push({ name: 'note', params: { id: note.id } })
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button
    class="fab fixed right-4 z-20 grid size-14 place-items-center rounded-full bg-primary text-on-primary shadow-float transition hover:bg-primary-strong active:scale-95 sm:right-6 lg:bottom-8 lg:right-8"
    :aria-label="t('notes.quick')"
    :title="t('notes.quick')"
    :disabled="busy"
    @click="create"
  >
    <LoaderCircle v-if="busy" class="size-6 animate-spin" />
    <NotebookPen v-else class="size-6" />
  </button>
</template>

<style scoped>
/* Telefonda pastki menyu ustida */
.fab {
  bottom: calc(5.75rem + env(safe-area-inset-bottom));
}
@media (min-width: 1024px) {
  .fab {
    bottom: 2rem;
  }
}
</style>
