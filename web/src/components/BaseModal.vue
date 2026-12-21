<script setup lang="ts">
import { X } from '@lucide/vue'
import { onBeforeUnmount, watch } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{ open: boolean; title?: string }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
}

watch(
  () => props.open,
  (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
    if (open) window.addEventListener('keydown', onKey)
    else window.removeEventListener('keydown', onKey)
  },
)

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  window.removeEventListener('keydown', onKey)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="open" class="fixed inset-0 z-50 bg-[#0d1412]/35 backdrop-blur-[2px]" @click="emit('close')" />
    </Transition>
    <Transition name="sheet">
      <div
        v-if="open"
        class="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex justify-center sm:inset-0 sm:items-center sm:p-6"
      >
        <div
          role="dialog"
          aria-modal="true"
          :aria-label="title"
          class="pointer-events-auto flex max-h-[92dvh] w-full flex-col overflow-hidden rounded-t-[1.75rem] border border-line bg-surface shadow-float sm:max-w-lg sm:rounded-[1.75rem]"
        >
          <div class="flex justify-center pt-3 sm:hidden">
            <span class="h-1.5 w-10 rounded-full bg-line" />
          </div>
          <header class="flex items-center justify-between gap-3 px-5 pt-3 sm:pt-5">
            <h2 class="text-lg font-bold">{{ title }}</h2>
            <button class="icon-btn -mr-2" :aria-label="t('common.close')" @click="emit('close')">
              <X class="size-5" />
            </button>
          </header>
          <div class="overflow-y-auto px-5 pb-5 pt-3">
            <slot />
          </div>
          <footer v-if="$slots.footer" class="border-t border-line bg-surface px-5 py-4 pb-safe sm:pb-4">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
