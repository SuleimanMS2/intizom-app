<script setup lang="ts">
import { Bot, Check, ChevronDown, Copy, KeyRound, LoaderCircle, Plus, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage, getApiBase } from '@/api/client'
import type { ApiToken, ApiTokenCreated } from '@/api/types'
import { langTag } from '@/i18n'
import { useUi } from '@/stores/ui'
import CollapseBox from './CollapseBox.vue'

const { t } = useI18n()
const ui = useUi()

const open = ref(false)
const loading = ref(false)
const creating = ref(false)
const revokingId = ref<number | null>(null)
const error = ref('')
const name = ref('')
const tokens = ref<ApiToken[]>([])
const justCreated = ref<string | null>(null)
const copiedKey = ref<'url' | 'token' | null>(null)

const mcpUrl = computed(() => {
  const base = getApiBase().replace(/\/+$/, '')
  return base ? `${base}/api/mcp` : `${window.location.origin}/api/mcp`
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    tokens.value = await api<ApiToken[]>('/tokens')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}

function toggle() {
  open.value = !open.value
  if (open.value && tokens.value.length === 0) void load()
}

async function copyText(text: string, which: 'url' | 'token') {
  try {
    await navigator.clipboard.writeText(text)
    copiedKey.value = which
    ui.toast(t('mcp.copied'))
    window.setTimeout(() => {
      if (copiedKey.value === which) copiedKey.value = null
    }, 1800)
  } catch {
    ui.toast(t('errors.generic'), 'error')
  }
}

async function create() {
  const clean = name.value.trim()
  if (!clean) return
  creating.value = true
  error.value = ''
  try {
    const created = await api<ApiTokenCreated>('/tokens', {
      method: 'POST',
      body: { name: clean },
    })
    justCreated.value = created.token
    name.value = ''
    tokens.value = [
      {
        id: created.id,
        name: created.name,
        prefix: created.prefix,
        last_used_at: created.last_used_at,
        created_at: created.created_at,
      },
      ...tokens.value,
    ]
    ui.toast(t('mcp.created'))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    creating.value = false
  }
}

async function revoke(id: number) {
  revokingId.value = id
  error.value = ''
  try {
    await api(`/tokens/${id}`, { method: 'DELETE' })
    tokens.value = tokens.value.filter((item) => item.id !== id)
    ui.toast(t('mcp.revoked'))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    revokingId.value = null
  }
}

function fmtDate(iso: string) {
  return new Intl.DateTimeFormat(langTag(), {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(new Date(iso))
}
</script>

<template>
  <section class="card overflow-hidden">
    <button
      class="flex w-full items-center gap-3 p-5 text-left transition hover:bg-surface-2/60"
      :aria-expanded="open"
      @click="toggle"
    >
      <Bot class="size-5 shrink-0 text-primary-strong" />
      <span class="min-w-0 flex-1">
        <span class="block font-bold">{{ t('mcp.title') }}</span>
        <span class="block text-sm text-muted">{{ t('mcp.subtitle') }}</span>
      </span>
      <ChevronDown class="size-5 shrink-0 text-muted transition-transform" :class="open ? 'rotate-180' : ''" />
    </button>

    <CollapseBox :open="open">
      <div class="space-y-4 border-t border-line px-5 py-4">
        <div>
          <p class="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">{{ t('mcp.endpoint') }}</p>
          <div class="flex items-center gap-2">
            <code class="min-w-0 flex-1 truncate rounded-xl bg-surface-2 px-3 py-2 text-xs font-medium">
              {{ mcpUrl }}
            </code>
            <button type="button" class="btn btn-soft shrink-0" @click="copyText(mcpUrl, 'url')">
              <Check v-if="copiedKey === 'url'" class="size-4 text-primary-strong" />
              <Copy v-else class="size-4" />
            </button>
          </div>
          <p class="mt-1.5 text-xs text-muted">{{ t('mcp.hint') }}</p>
        </div>

        <form class="flex gap-2" @submit.prevent="create">
          <input
            v-model="name"
            class="field min-w-0 flex-1"
            maxlength="80"
            required
            :placeholder="t('mcp.newName')"
            :aria-label="t('mcp.newName')"
          />
          <button type="submit" class="btn btn-primary shrink-0" :disabled="creating || !name.trim()">
            <LoaderCircle v-if="creating" class="size-4 animate-spin" />
            <Plus v-else class="size-4" />
            {{ t('mcp.create') }}
          </button>
        </form>

        <div v-if="justCreated" class="space-y-2 rounded-2xl border border-primary/30 bg-primary-soft/60 p-3.5">
          <p class="text-xs font-semibold text-primary-strong">{{ t('mcp.createdOnce') }}</p>
          <div class="flex items-center gap-2">
            <code class="min-w-0 flex-1 break-all rounded-xl bg-surface px-3 py-2 text-xs font-semibold">
              {{ justCreated }}
            </code>
            <button type="button" class="btn btn-primary shrink-0" @click="copyText(justCreated, 'token')">
              <Check v-if="copiedKey === 'token'" class="size-4" />
              <Copy v-else class="size-4" />
            </button>
          </div>
        </div>

        <p v-if="error" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger">{{ error }}</p>

        <div v-if="loading" class="flex justify-center py-4 text-muted">
          <LoaderCircle class="size-5 animate-spin" />
        </div>
        <p v-else-if="tokens.length === 0" class="py-2 text-sm text-muted">
          {{ t('mcp.empty') }}
        </p>
        <ul v-else class="divide-y divide-line rounded-2xl border border-line">
          <li v-for="tok in tokens" :key="tok.id" class="flex items-center gap-3 px-3.5 py-3">
            <KeyRound class="size-4 shrink-0 text-muted" />
            <div class="min-w-0 flex-1">
              <p class="truncate text-sm font-semibold">{{ tok.name }}</p>
              <p class="text-xs text-muted">
                <code>{{ tok.prefix }}…</code> ·
                {{ tok.last_used_at ? `${t('mcp.lastUsed')}: ${fmtDate(tok.last_used_at)}` : t('mcp.neverUsed') }}
              </p>
            </div>
            <button
              type="button"
              class="rounded-xl p-2 text-muted transition hover:bg-danger-soft hover:text-danger"
              :title="t('mcp.revoke')"
              :aria-label="t('mcp.revoke')"
              :disabled="revokingId === tok.id"
              @click="revoke(tok.id)"
            >
              <LoaderCircle v-if="revokingId === tok.id" class="size-4 animate-spin" />
              <Trash2 v-else class="size-4" />
            </button>
          </li>
        </ul>
      </div>
    </CollapseBox>
  </section>
</template>
