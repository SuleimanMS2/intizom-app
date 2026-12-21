<script setup lang="ts">
/** Ko'rinish almashtirgichi: Kartalar / Ro'yxat (Bugun sahifasida yana Oddiy) */
import { LayoutGrid, LayoutTemplate, Rows3 } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { ViewMode } from '@/composables/useViewMode'

withDefaults(defineProps<{ modelValue: ViewMode; modes?: ViewMode[] }>(), { modes: () => ['cards', 'list'] })
const emit = defineEmits<{ 'update:modelValue': [v: ViewMode] }>()
const { t } = useI18n()

const META = {
  classic: { label: 'habits.viewClassic', icon: LayoutTemplate },
  cards: { label: 'habits.viewCards', icon: LayoutGrid },
  list: { label: 'habits.viewList', icon: Rows3 },
} as const
</script>

<template>
  <div class="inline-flex shrink-0 rounded-2xl bg-surface-2 p-1" role="radiogroup" :aria-label="t('habits.view')">
    <button
      v-for="m in modes"
      :key="m"
      role="radio"
      :aria-checked="modelValue === m"
      class="flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-sm font-semibold transition"
      :class="modelValue === m ? 'bg-surface text-ink shadow-soft' : 'text-muted hover:text-ink'"
      @click="emit('update:modelValue', m)"
    >
      <component :is="META[m].icon" class="size-4" />
      <span>{{ t(META[m].label) }}</span>
    </button>
  </div>
</template>
