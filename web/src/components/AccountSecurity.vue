<script setup lang="ts">
import { ChevronDown, KeyRound, LoaderCircle, Mail, ShieldCheck } from '@lucide/vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { User } from '@/api/types'
import { useAuth } from '@/stores/auth'
import { useUi } from '@/stores/ui'
import CollapseBox from './CollapseBox.vue'

const { t } = useI18n()
const auth = useAuth()
const ui = useUi()

const open = ref<'email' | 'password' | null>(null)
const busy = ref(false)
const error = ref('')

const newEmail = ref('')
const emailPw = ref('')
const curPw = ref('')
const newPw = ref('')
const newPw2 = ref('')

function toggle(which: 'email' | 'password') {
  open.value = open.value === which ? null : which
  error.value = ''
  if (which === 'email') newEmail.value = auth.user?.email ?? ''
}

async function changeEmail() {
  error.value = ''
  busy.value = true
  try {
    auth.user = await api<User>('/auth/email', {
      method: 'POST',
      body: { email: newEmail.value.trim(), current_password: emailPw.value },
    })
    emailPw.value = ''
    open.value = null
    ui.toast(t('security.emailChanged'))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

async function changePassword() {
  error.value = ''
  if (newPw.value.length < 8) {
    error.value = t('security.tooShort')
    return
  }
  if (newPw.value !== newPw2.value) {
    error.value = t('security.mismatch')
    return
  }
  busy.value = true
  try {
    await api('/auth/password', {
      method: 'POST',
      body: { current_password: curPw.value, new_password: newPw.value },
    })
    curPw.value = newPw.value = newPw2.value = ''
    open.value = null
    ui.toast(t('security.passwordChanged'))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="card overflow-hidden">
    <div class="flex items-center gap-3 p-5 pb-3">
      <ShieldCheck class="size-5 text-primary-strong" />
      <p class="font-bold">{{ t('security.title') }}</p>
    </div>

    <!-- Email (login) -->
    <button class="flex w-full items-center gap-3 border-t border-line px-5 py-3.5 text-left transition hover:bg-surface-2/60" :aria-expanded="open === 'email'" @click="toggle('email')">
      <Mail class="size-5 shrink-0 text-muted" />
      <span class="min-w-0 flex-1">
        <span class="block font-semibold">{{ t('security.email') }}</span>
        <span class="block truncate text-sm text-muted">{{ auth.user?.email }}</span>
      </span>
      <ChevronDown class="size-5 text-muted transition-transform" :class="open === 'email' ? 'rotate-180' : ''" />
    </button>
    <CollapseBox :open="open === 'email'">
      <form class="space-y-3 px-5 pb-5" @submit.prevent="changeEmail">
        <input v-model="newEmail" type="email" required class="field" autocomplete="email" :aria-label="t('security.newEmail')" :placeholder="t('security.newEmail')" />
        <input v-model="emailPw" type="password" required class="field" autocomplete="current-password" :placeholder="t('security.currentPassword')" :aria-label="t('security.currentPassword')" />
        <p v-if="error && open === 'email'" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger">{{ error }}</p>
        <div class="flex justify-end">
          <button type="submit" class="btn btn-primary" :disabled="busy">
            <LoaderCircle v-if="busy" class="size-4 animate-spin" /> {{ t('common.save') }}
          </button>
        </div>
      </form>
    </CollapseBox>

    <!-- Parol -->
    <button class="flex w-full items-center gap-3 border-t border-line px-5 py-3.5 text-left transition hover:bg-surface-2/60" :aria-expanded="open === 'password'" @click="toggle('password')">
      <KeyRound class="size-5 shrink-0 text-muted" />
      <span class="flex-1 font-semibold">{{ t('security.password') }}</span>
      <ChevronDown class="size-5 text-muted transition-transform" :class="open === 'password' ? 'rotate-180' : ''" />
    </button>
    <CollapseBox :open="open === 'password'">
      <form class="space-y-3 px-5 pb-5" @submit.prevent="changePassword">
        <input v-model="curPw" type="password" required class="field" autocomplete="current-password" :placeholder="t('security.currentPassword')" :aria-label="t('security.currentPassword')" />
        <input v-model="newPw" type="password" required minlength="8" maxlength="72" class="field" autocomplete="new-password" :placeholder="t('security.newPassword')" :aria-label="t('security.newPassword')" />
        <input v-model="newPw2" type="password" required class="field" autocomplete="new-password" :placeholder="t('security.repeatPassword')" :aria-label="t('security.repeatPassword')" />
        <p v-if="error && open === 'password'" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger">{{ error }}</p>
        <div class="flex justify-end">
          <button type="submit" class="btn btn-primary" :disabled="busy">
            <LoaderCircle v-if="busy" class="size-4 animate-spin" /> {{ t('common.save') }}
          </button>
        </div>
      </form>
    </CollapseBox>
  </section>
</template>
