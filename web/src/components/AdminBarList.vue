<script setup lang="ts">
/** Admin statistikasi: tartiblangan ro'yxat, har qatorda ingichka chiziq (qiymat ulushi). */
import { computed } from 'vue'
import type { AdminCount } from '@/api/types'

const props = defineProps<{
  title: string
  items: AdminCount[]
  label: (item: AdminCount) => string
  fmt: (n: number) => string
  empty: string
  hint?: string
}>()

const max = computed(() => Math.max(1, ...props.items.map((i) => i.value)))
</script>

<template>
  <div class="card space-y-3 p-5">
    <div>
      <h3 class="font-bold">{{ title }}</h3>
      <p v-if="hint" class="text-xs text-muted">{{ hint }}</p>
    </div>
    <p v-if="!items.length" class="text-sm text-muted">{{ empty }}</p>
    <ul v-else class="space-y-3">
      <li v-for="item in items" :key="item.key" class="space-y-1.5">
        <div class="flex items-baseline justify-between gap-3 text-sm">
          <span class="min-w-0 truncate">{{ label(item) }}</span>
          <span class="shrink-0 font-bold tabular-nums">{{ fmt(item.value) }}</span>
        </div>
        <div class="h-2 rounded-full bg-surface-2">
          <div
            class="h-2 rounded-full bg-primary transition-[width] duration-700"
            :style="{ width: item.value ? `${Math.max(2, (item.value / max) * 100)}%` : '0%' }"
          />
        </div>
      </li>
    </ul>
  </div>
</template>
