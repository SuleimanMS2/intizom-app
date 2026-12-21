<script setup lang="ts">
import { ChevronRight, Languages, LoaderCircle, LogOut, MessageSquareHeart, Moon, ShieldCheck, Sparkles, Sun } from '@lucide/vue'
import { computed, ref, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { errorMessage } from '@/api/client'
import AccountSecurity from '@/components/AccountSecurity.vue'
import ApiTokens from '@/components/ApiTokens.vue'
import FeedbackDialog from '@/components/FeedbackDialog.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import MenuSections from '@/components/MenuSections.vue'
import NotificationSettings from '@/components/NotificationSettings.vue'
import PrayerSettings from '@/components/PrayerSettings.vue'
import ServerSettings from '@/components/ServerSettings.vue'
import { Capacitor } from '@capacitor/core'
import { locale as currentLocale } from '@/i18n'
import { IDENTITY_EXAMPLES } from '@/i18n/content'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'

const auth = useAuth()
const ui = useUi()
const router = useRouter()
const isNative = Capacitor.isNativePlatform()
const cfg = useConfig()
const feedbackOpen = ref(false)
const { t, locale } = useI18n()

const name = ref('')
const identity = ref('')
const saving = ref(false)

watchEffect(() => {
  name.value = auth.user?.name ?? ''
  identity.value = auth.user?.identity ?? ''
})

const dirty = computed(
  () => name.value.trim() !== (auth.user?.name ?? '') || identity.value.trim() !== (auth.user?.identity ?? ''),
)
const initial = computed(() => auth.user?.name?.trim()[0]?.toUpperCase() ?? '🙂')
const examples = computed(() => {
  void locale.value
  return IDENTITY_EXAMPLES[currentLocale()]
})

async function save() {
  if (!name.value.trim()) {
    ui.toast(t('profile.nameEmpty'), 'error')
    return
  }
  saving.value = true
  try {
    await auth.update({ name: name.value.trim(), identity: identity.value.trim() })
    ui.toast(t('profile.saved'))
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    saving.value = false
  }
}

function logout() {
  auth.logout()
  router.replace({ name: 'login' })
}
</script>

<template>
  <div class="space-y-5">
    <header class="flex items-center gap-4">
      <span class="grid size-16 shrink-0 place-items-center rounded-3xl bg-primary-soft text-2xl font-extrabold text-primary-strong">
        {{ initial }}
      </span>
      <div class="min-w-0">
        <h1 class="truncate text-2xl font-extrabold tracking-tight">{{ auth.user?.name }}</h1>
        <p class="truncate text-sm text-muted">{{ auth.user?.email }}</p>
      </div>
    </header>

    <form class="card space-y-5 p-5" @submit.prevent="save">
      <div>
        <label for="p-name" class="mb-1.5 block text-sm font-semibold">{{ t('profile.name') }}</label>
        <input id="p-name" v-model="name" class="field" maxlength="100" autocomplete="given-name" />
      </div>

      <div class="rounded-2xl bg-primary-soft/60 p-4">
        <label for="p-identity" class="flex items-center gap-2 font-bold">
          <Sparkles class="size-4 text-primary-strong" /> {{ t('profile.identityTitle') }}
        </label>
        <p class="mb-3 mt-1 text-sm text-muted">
          {{ t('profile.identityText') }}
        </p>
        <div class="flex items-center gap-2">
          <span class="shrink-0 font-semibold text-muted">{{ t('profile.identityPrefix') }}</span>
          <input id="p-identity" v-model="identity" class="field" maxlength="300" :placeholder="t('profile.identityPh')" />
        </div>
        <div class="mt-2 flex flex-wrap gap-1.5">
          <button
            v-for="e in examples"
            :key="e"
            type="button"
            class="rounded-full border border-primary/25 bg-surface px-2.5 py-1 text-xs font-medium text-primary-strong transition hover:bg-primary-soft"
            @click="identity = e"
          >
            {{ e }}
          </button>
        </div>
      </div>

      <div class="flex justify-end">
        <button type="submit" class="btn btn-primary" :disabled="!dirty || saving">
          <LoaderCircle v-if="saving" class="size-4 animate-spin" /> {{ t('common.save') }}
        </button>
      </div>
    </form>

    <MenuSections />

    <PrayerSettings v-if="cfg.config.features.prayer" />

    <NotificationSettings />

    <AccountSecurity />

    <ApiTokens />

    <section class="card divide-y divide-line overflow-hidden">
      <button class="flex w-full items-center gap-3 p-5 text-left transition hover:bg-surface-2/60" @click="feedbackOpen = true">
        <MessageSquareHeart class="size-5 shrink-0 text-primary-strong" />
        <span class="flex-1">
          <span class="block font-semibold">{{ t('feedback.open') }}</span>
          <span class="block text-sm text-muted">{{ t('feedback.openHint') }}</span>
        </span>
        <ChevronRight class="size-5 text-muted" />
      </button>
      <RouterLink v-if="auth.user?.is_admin" to="/admin" class="flex items-center gap-3 p-5 transition hover:bg-surface-2/60">
        <ShieldCheck class="size-5 shrink-0 text-accent-ink" />
        <span class="flex-1 font-semibold">{{ t('admin.title') }}</span>
        <ChevronRight class="size-5 text-muted" />
      </RouterLink>
    </section>

    <section class="card divide-y divide-line">
      <div class="flex flex-wrap items-center justify-between gap-4 p-5">
        <div class="flex items-start gap-3">
          <Languages class="mt-0.5 size-5 shrink-0 text-primary-strong" />
          <div>
            <p class="font-semibold">{{ t('lang.title') }}</p>
            <p class="text-sm text-muted">{{ t('lang.subtitle') }}</p>
          </div>
        </div>
        <LanguageSwitch />
      </div>
      <div class="flex items-center justify-between gap-4 p-5">
        <div>
          <p class="font-semibold">{{ t('profile.themeTitle') }}</p>
          <p class="text-sm text-muted">{{ t('profile.themeSub') }}</p>
        </div>
        <div class="inline-flex rounded-xl bg-surface-2 p-1">
          <button
            class="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-semibold transition"
            :class="!ui.dark ? 'bg-surface text-ink shadow-soft' : 'text-muted'"
            @click="ui.setDark(false)"
          >
            <Sun class="size-4" /><span class="max-sm:hidden">{{ t('theme.light') }}</span>
          </button>
          <button
            class="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-semibold transition"
            :class="ui.dark ? 'bg-surface text-ink shadow-soft' : 'text-muted'"
            @click="ui.setDark(true)"
          >
            <Moon class="size-4" /><span class="max-sm:hidden">{{ t('theme.dark') }}</span>
          </button>
        </div>
      </div>
      <button class="flex w-full items-center gap-3 p-5 text-left font-semibold text-danger transition hover:bg-danger-soft/50" @click="logout">
        <LogOut class="size-5" /> {{ t('profile.logout') }}
      </button>
    </section>

    <ServerSettings v-if="isNative" class="bg-surface" />

    <p class="text-center text-xs text-muted">Intizom · 0.1.0</p>

    <FeedbackDialog :open="feedbackOpen" @close="feedbackOpen = false" />
  </div>
</template>
