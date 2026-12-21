<script setup lang="ts">
/** So'nggi haftalar bo'yicha faollik xaritasi (Statistika) */
import { useI18n } from 'vue-i18n'
import type { HeatDay } from '@/api/types'
import { formatDay, weekdaysShort } from '@/lib/date'

defineProps<{ heatmap: HeatDay[]; today: string; weeks: number }>()
const { t } = useI18n()

function level(d: HeatDay): number {
  if (!d.scheduled && !d.done) return -1
  const r = d.scheduled ? d.done / d.scheduled : 1
  if (r === 0) return 0
  if (r < 0.34) return 1
  if (r < 0.67) return 2
  if (r < 1) return 3
  return 4
}
const LEVEL_MIX = [0, 28, 50, 75, 100]
function cellStyle(lv: number) {
  if (lv < 1) return {}
  return { background: `color-mix(in oklab, var(--primary) ${LEVEL_MIX[lv]}%, var(--surface-2))` }
}
</script>

<template>
<section class="card p-4 sm:p-5">
  <div class="mb-4 flex items-center justify-between">
    <h2 class="font-bold">{{ t('stats.weeks', { n: weeks }) }}</h2>
    <div class="flex items-center gap-1 text-xs text-muted">
      <span>{{ t('stats.less') }}</span>
      <span class="size-3 rounded-[3px] bg-surface-2" />
      <span v-for="lv in [1, 2, 3, 4]" :key="lv" class="size-3 rounded-[3px]" :style="cellStyle(lv)" />
      <span>{{ t('stats.more') }}</span>
    </div>
  </div>
  <div class="flex gap-2">
    <div class="grid grid-rows-7 gap-1 text-[10px] font-semibold leading-none text-muted">
      <span v-for="(d, i) in weekdaysShort()" :key="d" class="flex items-center" :class="i % 2 ? 'invisible' : ''">{{ d }}</span>
    </div>
    <div class="grid flex-1 grid-flow-col grid-rows-7 gap-1" style="grid-auto-columns: minmax(0, 1fr)">
      <span
        v-for="d in heatmap"
        :key="d.date"
        class="aspect-square rounded-[4px]"
        :class="[
          level(d) < 1 ? 'bg-surface-2' : '',
          level(d) === -1 ? 'opacity-50' : '',
          d.date === today ? 'ring-2 ring-accent ring-offset-1 ring-offset-surface' : '',
        ]"
        :style="cellStyle(level(d))"
        :title="`${formatDay(d.date)}: ${d.done}/${d.scheduled}`"
      />
    </div>
  </div>
</section>

</template>
