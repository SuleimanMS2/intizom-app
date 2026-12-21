<script setup lang="ts">
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { LOCALES, setLocale, type Locale } from '@/i18n'
import { updateTitle } from '@/router'

withDefaults(defineProps<{ compact?: boolean }>(), { compact: false })
const { locale, t } = useI18n()

watch(locale, () => updateTitle())

function choose(l: Locale) {
  setLocale(l)
}
</script>

<template>
  <!-- To'liq nomlar juda tor ekranda (<360px) sig'maydi — u yerda 2×2 to'r -->
  <div
    class="rounded-xl bg-surface-2 p-1"
    :class="compact ? 'inline-flex' : 'grid grid-cols-2 gap-1 min-[360px]:inline-flex min-[360px]:gap-0'"
    role="radiogroup"
    :aria-label="t('lang.title')"
  >
    <button
      v-for="l in LOCALES"
      :key="l.key"
      role="radio"
      :aria-checked="locale === l.key"
      class="whitespace-nowrap rounded-lg px-2.5 py-1.5 text-sm font-semibold transition"
      :class="locale === l.key ? 'bg-surface text-ink shadow-soft' : 'text-muted hover:text-ink'"
      :title="l.label"
      @click="choose(l.key)"
    >
      {{ compact ? l.short : l.label }}
    </button>
  </div>
</template>
