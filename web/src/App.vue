<script setup lang="ts">
import ReminderHost from '@/components/ReminderHost.vue'
import ToastHost from '@/components/ToastHost.vue'
</script>

<template>
  <RouterView />
  <ToastHost />
  <ReminderHost />
</template>
