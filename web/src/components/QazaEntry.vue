<script setup lang="ts">
/** Qazo sahifasiga kirish: qolgan son va bugungi o'qilganlar bilan ixcham qator */
import { ArrowRight } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api/client'
import type { QazaState } from '@/api/types'
import { groupNum, QAZA_PRAYERS, SKY } from '@/lib/qaza'

const { t } = useI18n()
const state = ref<QazaState | null>(null)

onMounted(async () => {
  try {
    state.value = await api<QazaState>('/qaza', { query: { tz: new Date().getTimezoneOffset() } })
  } catch {
    /* kirish qatori ikkinchi darajali */
  }
})

const remaining = computed(() => state.value?.items.reduce((s, i) => s + i.remaining, 0) ?? 0)
const sky = `linear-gradient(${QAZA_PRAYERS.map((p) => SKY[p]).join(', ')})`
</script>

<template>
  <RouterLink to="/qaza" class="entry group">
    <span class="bar" :style="{ background: sky }" aria-hidden="true" />
    <span class="min-w-0 flex-1">
      <span class="block font-bold">{{ t('titles.qaza') }}</span>
      <span class="block truncate text-[13px] text-muted">
        <template v-if="state?.plan">
          {{ t('qaza.entryLeft', { n: groupNum(remaining) }) }}<template v-if="state.today_done"> · {{ t('qaza.entryToday', { n: state.today_done }) }}</template>
        </template>
        <template v-else>{{ t('qaza.entryStart') }}</template>
      </span>
    </span>
    <ArrowRight class="size-4 shrink-0 text-muted transition-transform group-hover:translate-x-0.5" />
  </RouterLink>
</template>

<style scoped>
.entry {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 0.75rem 1rem 0.75rem 0.85rem;
  border-radius: 1rem;
  background: var(--surface);
  border: 1px solid var(--line);
  transition: border-color 0.2s, transform 0.2s;
}
.entry:hover {
  border-color: color-mix(in oklab, var(--accent) 45%, var(--line));
}
.bar {
  width: 5px;
  align-self: stretch;
  border-radius: 9999px;
}
</style>
