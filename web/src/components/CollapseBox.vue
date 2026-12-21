<script setup lang="ts">
/**
 * Silliq ochiladigan/yopiladigan blok: balandlik 0 dan haqiqiy balandlikkacha
 * (CSS grid 0fr → 1fr) va shaffoflik bilan o'zgaradi. Yopiq holatda klaviatura
 * fokusidan chiqariladi (inert).
 */
defineProps<{ open: boolean }>()
</script>

<template>
  <div class="collapse-box" :class="{ 'is-open': open }" :inert="!open" :aria-hidden="!open">
    <div class="collapse-inner">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.collapse-box {
  display: grid;
  grid-template-rows: 0fr;
  opacity: 0;
  transition:
    grid-template-rows 0.35s cubic-bezier(0.2, 0.8, 0.2, 1),
    opacity 0.25s ease;
}
.collapse-box.is-open {
  grid-template-rows: 1fr;
  opacity: 1;
}
.collapse-inner {
  min-height: 0;
  overflow: hidden;
}
</style>
