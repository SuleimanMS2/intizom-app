<script setup lang="ts">
import { CircleCheck, Info, X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { useUi } from '@/stores/ui'

const ui = useUi()
const { t } = useI18n()
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 bottom-24 z-[70] flex flex-col items-center gap-2 px-4 lg:bottom-6"
    aria-live="polite"
  >
    <TransitionGroup name="toast">
      <div
        v-for="toast in ui.toasts"
        :key="toast.id"
        class="pointer-events-auto flex w-full max-w-sm items-center gap-3 rounded-2xl border border-line bg-surface px-4 py-3 text-sm shadow-float"
      >
        <CircleCheck v-if="toast.kind === 'success'" class="size-5 shrink-0 text-primary" />
        <Info v-else class="size-5 shrink-0" :class="toast.kind === 'error' ? 'text-danger' : 'text-muted'" />
        <span class="flex-1 font-medium">{{ toast.text }}</span>
        <button
          v-if="toast.action"
          class="rounded-lg px-2 py-1 font-semibold text-primary-strong hover:bg-primary-soft"
          @click="toast.action.run(); ui.dismiss(toast.id)"
        >
          {{ toast.action.label }}
        </button>
        <button class="text-muted hover:text-ink" :aria-label="t('common.close')" @click="ui.dismiss(toast.id)">
          <X class="size-4" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>
