<script setup lang="ts">
import { Check, CircleAlert, LoaderCircle, Server } from '@lucide/vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { getApiBase, pingServer, setApiBase } from '@/api/client'
import CollapseBox from './CollapseBox.vue'

const { t } = useI18n()
const open = ref(false)
const url = ref(getApiBase())
const state = ref<'idle' | 'checking' | 'ok' | 'fail'>('idle')

function normalize(v: string) {
  let s = v.trim()
  if (s && !/^https?:\/\//i.test(s)) s = `http://${s}`
  return s.replace(/\/+$/, '')
}

async function check() {
  const value = normalize(url.value)
  url.value = value
  state.value = 'checking'
  const ok = await pingServer(value)
  state.value = ok ? 'ok' : 'fail'
  if (ok) setApiBase(value)
}
</script>

<template>
  <div class="rounded-2xl border border-line">
    <button
      type="button"
      class="flex w-full items-center gap-2 px-4 py-3 text-left text-sm font-semibold text-muted"
      :aria-expanded="open"
      @click="open = !open"
    >
      <Server class="size-4" />
      <span class="flex-1">{{ t('server.title') }}</span>
      <span class="truncate text-xs font-medium tabular-nums">{{ getApiBase().replace(/^https?:\/\//, '') }}</span>
    </button>
    <CollapseBox :open="open">
      <form class="space-y-2 px-4 pb-4" @submit.prevent="check">
        <p class="text-xs text-muted">{{ t('server.hint') }}</p>
        <div class="flex gap-2">
          <input
            v-model="url"
            class="field py-2! text-sm"
            inputmode="url"
            autocapitalize="off"
            autocomplete="off"
            spellcheck="false"
            placeholder="http://192.168.1.10:8000"
            :aria-label="t('server.title')"
          />
          <button type="submit" class="btn btn-soft shrink-0 px-3! py-2! text-sm" :disabled="state === 'checking' || !url.trim()">
            <LoaderCircle v-if="state === 'checking'" class="size-4 animate-spin" />
            {{ t('server.check') }}
          </button>
        </div>
        <p v-if="state === 'ok'" class="flex items-center gap-1.5 text-sm font-medium text-primary-strong">
          <Check class="size-4" /> {{ t('server.ok') }}
        </p>
        <p v-else-if="state === 'fail'" class="flex items-start gap-1.5 text-sm font-medium text-danger">
          <CircleAlert class="mt-0.5 size-4 shrink-0" /> {{ t('server.fail') }}
        </p>
      </form>
    </CollapseBox>
  </div>
</template>
