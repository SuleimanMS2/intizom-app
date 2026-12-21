<script setup lang="ts">
import { CircleCheck, Info, TriangleAlert, X } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useConfig } from '@/stores/config'
import { toCyrillic } from '@/i18n/translit'
import CollapseBox from './CollapseBox.vue'

const cfg = useConfig()
const { t, locale } = useI18n()

const a = computed(() => cfg.config.announcement)
const text = computed(() => {
  const all = a.value.text
  // Kirill uchun alohida matn kiritilmaydi — o'zbekchasi o'giriladi
  if (locale.value === 'kr') return (all.uz && toCyrillic(all.uz)) || all.ru || all.en
  return all[locale.value as 'uz' | 'ru' | 'en'] || all.uz || all.ru || all.en
})
const visible = computed(() => a.value.active && !!text.value && cfg.dismissed !== a.value.version)

const TONES = {
  info: { cls: 'bg-[color-mix(in_oklab,#6e9fc4_16%,var(--surface))] border-[color-mix(in_oklab,#6e9fc4_40%,var(--line))]', icon: Info, color: '#3d77a8' },
  success: { cls: 'bg-primary-soft border-primary/30', icon: CircleCheck, color: 'var(--primary-strong)' },
  warning: { cls: 'bg-accent-soft border-accent/40', icon: TriangleAlert, color: 'var(--accent-ink)' },
}
const tone = computed(() => TONES[a.value.tone] ?? TONES.info)
</script>

<template>
  <CollapseBox :open="visible">
    <div class="pb-4">
      <div class="flex items-start gap-3 rounded-2xl border px-4 py-3" :class="tone.cls" role="status">
        <component :is="tone.icon" class="mt-0.5 size-5 shrink-0" :style="{ color: tone.color }" />
        <p class="min-w-0 flex-1 whitespace-pre-line text-sm font-medium leading-relaxed">{{ text }}</p>
        <button class="icon-btn -my-1 -mr-2 size-8! shrink-0" :aria-label="t('common.close')" @click="cfg.dismissAnnouncement()">
          <X class="size-4" />
        </button>
      </div>
    </div>
  </CollapseBox>
</template>
