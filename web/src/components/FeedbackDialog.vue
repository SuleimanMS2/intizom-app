<script setup lang="ts">
import { Capacitor } from '@capacitor/core'
import { LoaderCircle, Send } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { FeedbackKind } from '@/api/types'
import { useUi } from '@/stores/ui'
import BaseModal from './BaseModal.vue'

const APP_VERSION = '0.1.0'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()
const { t, locale } = useI18n()
const ui = useUi()

const kind = ref<FeedbackKind>('idea')
const rating = ref<number | null>(null)
const message = ref('')
const sending = ref(false)
const error = ref('')
const input = ref<HTMLTextAreaElement | null>(null)

const KINDS = computed<{ key: FeedbackKind; emoji: string; label: string }[]>(() => [
  { key: 'idea', emoji: '💡', label: t('feedback.idea') },
  { key: 'bug', emoji: '🐞', label: t('feedback.bug') },
  { key: 'other', emoji: '💬', label: t('feedback.other') },
])
const FACES = ['😞', '😐', '🙂', '😊', '🤩']

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    error.value = ''
    await nextTick()
    input.value?.focus()
  },
)

async function send() {
  const text = message.value.trim()
  if (text.length < 3) {
    error.value = t('feedback.tooShort')
    input.value?.focus()
    return
  }
  sending.value = true
  error.value = ''
  try {
    await api('/feedback', {
      method: 'POST',
      body: {
        kind: kind.value,
        message: text,
        rating: rating.value,
        platform: Capacitor.getPlatform(),
        app_version: APP_VERSION,
        locale: locale.value,
      },
    })
    ui.toast(t('feedback.thanks'))
    message.value = ''
    rating.value = null
    kind.value = 'idea'
    emit('close')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <BaseModal :open="open" :title="t('feedback.title')" @close="emit('close')">
    <form id="feedback-form" class="space-y-4" @submit.prevent="send">
      <p class="text-sm text-muted">{{ t('feedback.lead') }}</p>

      <div class="grid grid-cols-3 gap-2">
        <button
          v-for="k in KINDS"
          :key="k.key"
          type="button"
          class="flex flex-col items-center gap-1 rounded-xl border px-2 py-2.5 text-sm font-semibold transition"
          :class="kind === k.key ? 'border-primary bg-primary-soft text-primary-strong' : 'border-line hover:bg-surface-2'"
          :aria-pressed="kind === k.key"
          @click="kind = k.key"
        >
          <span class="text-xl leading-none">{{ k.emoji }}</span>{{ k.label }}
        </button>
      </div>

      <div>
        <label for="fb-message" class="mb-1.5 block text-sm font-semibold">
          {{ kind === 'bug' ? t('feedback.bugLabel') : t('feedback.messageLabel') }}
        </label>
        <textarea
          id="fb-message"
          ref="input"
          v-model="message"
          rows="5"
          maxlength="5000"
          class="field resize-y"
          :placeholder="kind === 'bug' ? t('feedback.bugPh') : t('feedback.messagePh')"
        />
      </div>

      <div>
        <p class="mb-1.5 text-sm font-semibold">{{ t('feedback.rating') }}</p>
        <div class="flex gap-1.5" role="radiogroup" :aria-label="t('feedback.rating')">
          <button
            v-for="(face, i) in FACES"
            :key="face"
            type="button"
            role="radio"
            :aria-checked="rating === i + 1"
            :aria-label="`${i + 1} / 5`"
            class="grid size-11 place-items-center rounded-xl border text-2xl transition hover:scale-110"
            :class="rating === i + 1 ? 'border-primary bg-primary-soft' : 'border-line grayscale-[60%] opacity-70 hover:grayscale-0 hover:opacity-100'"
            @click="rating = rating === i + 1 ? null : i + 1"
          >
            {{ face }}
          </button>
        </div>
      </div>

      <p v-if="error" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger">{{ error }}</p>
      <p class="text-xs text-muted">🔒 {{ t('feedback.private') }}</p>
    </form>

    <template #footer>
      <div class="flex gap-2">
        <button type="button" class="btn btn-ghost flex-1 border border-line" @click="emit('close')">{{ t('common.cancel') }}</button>
        <button type="submit" form="feedback-form" class="btn btn-primary flex-[2]" :disabled="sending">
          <LoaderCircle v-if="sending" class="size-4 animate-spin" />
          <Send v-else class="size-4" />
          {{ t('feedback.send') }}
        </button>
      </div>
    </template>
  </BaseModal>
</template>
