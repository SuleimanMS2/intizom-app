<script setup lang="ts">
import { ArrowLeft, CalendarCheck, Eye, EyeOff, Flame, LoaderCircle, Moon, Sprout, Sun } from '@lucide/vue'
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { errorMessage } from '@/api/client'
import AppLogo from '@/components/AppLogo.vue'
import BrandBackdrop from '@/components/BrandBackdrop.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import ServerSettings from '@/components/ServerSettings.vue'
import { Capacitor } from '@capacitor/core'
import { badGmail, suggestEmail } from '@/lib/email'
import { colorOf } from '@/lib/habits'
import { useAuth } from '@/stores/auth'
import { useUi } from '@/stores/ui'

type Mode = 'login' | 'register'
const props = defineProps<{ mode: Mode }>()
const auth = useAuth()
const ui = useUi()
const router = useRouter()
const route = useRoute()
const { t } = useI18n()

const name = ref('')
const email = ref('')
const password = ref('')
const showPw = ref(false)
const loading = ref(false)
const error = ref('')
const isLogin = computed(() => props.mode === 'login')
const isNative = Capacitor.isNativePlatform()
const nameInput = ref<HTMLInputElement | null>(null)
const emailInput = ref<HTMLInputElement | null>(null)

// Email imlo xatosi: "ali@gmial.com" → "ali@gmail.com" taklifi
const emailTouched = ref(false)
const suggestion = computed(() => suggestEmail(email.value.trim()))
// Kirishda ogohlantirishdan keyin aynan shu manzil bilan qayta bosilsa — yuboriladi (eski hisoblar uchun)
const typoConfirmed = ref('')

function applySuggestion() {
  if (!suggestion.value) return
  email.value = suggestion.value
  error.value = ''
  emailInput.value?.focus()
}

const TABS: Mode[] = ['login', 'register']

const features = computed(() => [
  { icon: Sprout, color: 'sage', title: t('auth.f1t'), text: t('auth.f1') },
  {
    icon: CalendarCheck,
    color: 'sky',
    title: t('auth.f2t'),
    text: t('auth.f2'),
  },
  { icon: Flame, color: 'peach', title: t('auth.f3t'), text: t('auth.f3') },
])

// Tab almashganda manzil ham o'zgaradi (/login ↔ /register) — kiritilgan email va parol saqlanadi
async function setMode(m: Mode) {
  if (m === props.mode) return
  error.value = ''
  await router.replace({ name: m, query: route.query })
  await nextTick()
  if (m === 'register' && !name.value) nameInput.value?.focus()
  else if (!email.value) emailInput.value?.focus()
}

// Klaviatura: ← → tablar orasida
function onTabKey(e: KeyboardEvent) {
  if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
  e.preventDefault()
  const next = TABS[(TABS.indexOf(props.mode) + 1) % TABS.length]
  setMode(next)
  nextTick(() => document.getElementById(`tab-${next}`)?.focus())
}

async function submit() {
  error.value = ''
  const mail = email.value.trim()
  if (suggestion.value && (!isLogin.value || typoConfirmed.value !== mail)) {
    emailTouched.value = true
    typoConfirmed.value = mail
    error.value = t(isLogin.value ? 'auth.emailTypoLogin' : 'auth.emailTypo')
    emailInput.value?.focus()
    return
  }
  if (!isLogin.value && badGmail(mail)) {
    error.value = t('auth.gmailInvalid')
    emailInput.value?.focus()
    return
  }
  if (!isLogin.value && password.value.length < 6) {
    error.value = t('auth.shortPw')
    return
  }
  loading.value = true
  try {
    if (isLogin.value) await auth.login(email.value.trim(), password.value)
    else await auth.register(name.value.trim(), email.value.trim(), password.value)
    const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
    router.replace(next)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="brand relative flex min-h-dvh flex-col overflow-x-clip bg-bg text-ink">
    <BrandBackdrop />

    <!-- Yuqori qator -->
    <header class="relative z-[1] mx-auto flex h-16 w-full max-w-6xl items-center gap-2 px-4 sm:px-6">
      <RouterLink v-if="!isNative" to="/welcome" class="shrink-0" aria-label="Intizom"><AppLogo animated /></RouterLink>
      <AppLogo v-else />
      <div class="ml-auto flex items-center gap-1.5 sm:gap-2">
        <RouterLink v-if="!isNative" to="/welcome" class="btn btn-ghost hidden px-3! text-sm sm:inline-flex">
          <ArrowLeft class="size-4" /> {{ t('auth.home') }}
        </RouterLink>
        <LanguageSwitch compact />
        <button
          class="icon-btn"
          :aria-label="ui.dark ? t('theme.toLight') : t('theme.toDark')"
          :title="ui.dark ? t('theme.toLight') : t('theme.toDark')"
          @click="ui.setDark(!ui.dark)"
        >
          <Transition name="spin" mode="out-in">
            <Sun v-if="ui.dark" key="sun" class="size-5" />
            <Moon v-else key="moon" class="size-5" />
          </Transition>
        </button>
      </div>
    </header>

    <main
      class="relative z-[1] mx-auto grid w-full max-w-6xl flex-1 items-center gap-12 px-4 pb-12 pt-4 sm:px-6 lg:grid-cols-[1fr_minmax(0,28rem)] lg:gap-16 lg:pb-20"
    >
      <!-- Chap: shior va imkoniyatlar (kompyuterda) -->
      <section class="hidden lg:block">
        <h1 class="rise text-[clamp(2.4rem,4.4vw,3.6rem)] font-extrabold leading-[1.05] tracking-tight">
          {{ t('landing.hero.title1').replace(/ (\S+)$/, ' $1') }}
          <span class="title-accent block">{{ t('landing.hero.title2') }}</span>
        </h1>
        <p class="rise mt-5 max-w-md text-lg leading-relaxed text-muted" style="--d: 80ms">
          {{ t('auth.lead') }}
        </p>

        <ul class="mt-10 max-w-md space-y-3">
          <li
            v-for="(f, i) in features"
            :key="f.title"
            class="glass-card rise flex items-center gap-4 p-4"
            :style="{ '--d': `${160 + i * 90}ms`, '--c': colorOf(f.color) }"
          >
            <span class="icon-tile"><component :is="f.icon" class="size-5" /></span>
            <div>
              <p class="font-bold">{{ f.title }}</p>
              <p class="text-sm text-muted">{{ f.text }}</p>
            </div>
          </li>
        </ul>
      </section>

      <!-- O'ng: forma -->
      <section class="relative mx-auto w-full max-w-md">
        <div class="form-glow" aria-hidden="true" />
        <div class="glass-card rise relative p-5 sm:p-8" style="--d: 60ms">
          <h2 class="text-[1.75rem] font-extrabold tracking-tight sm:text-3xl">
            {{ t('auth.welcome') }}
          </h2>
          <p class="mt-1.5 text-muted">{{ t('auth.welcomeLead') }}</p>

          <!-- Kirish / Ro'yxatdan o'tish -->
          <div class="tabs mt-6" role="tablist" :aria-label="t('auth.tabs')" :class="{ 'is-register': !isLogin }" @keydown="onTabKey">
            <span class="tab-pill" aria-hidden="true" />
            <button
              v-for="m in TABS"
              :id="`tab-${m}`"
              :key="m"
              type="button"
              role="tab"
              class="tab"
              :class="{ 'is-active': props.mode === m }"
              :aria-selected="props.mode === m"
              aria-controls="auth-form"
              :tabindex="props.mode === m ? 0 : -1"
              @click="setMode(m)"
            >
              {{ m === 'login' ? t('auth.login') : t('auth.register') }}
            </button>
          </div>

          <form id="auth-form" class="mt-6" role="tabpanel" :aria-labelledby="`tab-${props.mode}`" @submit.prevent="submit">
            <!-- Ism faqat ro'yxatdan o'tishda — silliq ochiladi -->
            <div class="name-slot" :class="{ open: !isLogin }" :aria-hidden="isLogin">
              <div class="min-h-0 overflow-hidden">
                <div class="pb-4">
                  <label for="name" class="mb-1.5 block text-sm font-semibold">{{ t('auth.name') }}</label>
                  <input
                    id="name"
                    ref="nameInput"
                    v-model="name"
                    class="field"
                    autocomplete="given-name"
                    :required="!isLogin"
                    :disabled="isLogin"
                    maxlength="100"
                    :placeholder="t('auth.namePh')"
                  />
                </div>
              </div>
            </div>

            <div class="space-y-4">
              <div>
                <label for="email" class="mb-1.5 block text-sm font-semibold">{{ t('auth.email') }}</label>
                <input
                  id="email"
                  ref="emailInput"
                  v-model="email"
                  type="email"
                  class="field"
                  autocomplete="email"
                  required
                  :placeholder="t('auth.emailPh')"
                  :aria-invalid="emailTouched && !!suggestion"
                  :aria-describedby="emailTouched && suggestion ? 'email-hint' : undefined"
                  @blur="emailTouched = true"
                />
                <Transition name="fade">
                  <p v-if="emailTouched && suggestion" id="email-hint" class="mt-1.5 text-sm text-muted">
                    {{ t('auth.didYouMean') }}
                    <button type="button" class="suggest-btn" @click="applySuggestion">{{ suggestion }}</button>
                  </p>
                </Transition>
              </div>
              <div>
                <label for="password" class="mb-1.5 block text-sm font-semibold">{{ t('auth.password') }}</label>
                <div class="relative">
                  <input
                    id="password"
                    v-model="password"
                    :type="showPw ? 'text' : 'password'"
                    class="field pr-12"
                    :autocomplete="isLogin ? 'current-password' : 'new-password'"
                    required
                    maxlength="72"
                    :placeholder="isLogin ? '••••••' : t('auth.passwordPh')"
                  />
                  <button
                    type="button"
                    class="icon-btn absolute right-1 top-1/2 -translate-y-1/2"
                    :aria-label="showPw ? t('auth.hidePw') : t('auth.showPw')"
                    @click="showPw = !showPw"
                  >
                    <EyeOff v-if="showPw" class="size-5" />
                    <Eye v-else class="size-5" />
                  </button>
                </div>
              </div>

              <Transition name="fade">
                <p v-if="error" class="rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger" role="alert">
                  {{ error }}
                </p>
              </Transition>

              <button type="submit" class="btn btn-primary submit w-full py-3.5! text-base" :disabled="loading">
                <LoaderCircle v-if="loading" class="size-5 animate-spin" />
                <Transition name="swap" mode="out-in">
                  <span :key="props.mode">{{ isLogin ? t('auth.login') : t('auth.register') }}</span>
                </Transition>
              </button>
            </div>
          </form>

          <p class="mt-5 text-center text-xs font-semibold text-muted">
            {{ t('auth.signupNote') }}
          </p>

          <ServerSettings v-if="isNative" class="mt-6" />
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
/* Gradient chetli shishasimon karta (ranglar .brand dan) */
.glass-card {
  border: 1px solid transparent;
  border-radius: 1.5rem;
  background:
    var(--card-bg) padding-box,
    var(--card-edge) border-box;
  box-shadow: var(--shadow-lg);
}

.form-glow {
  position: absolute;
  inset: 10% 6%;
  border-radius: 3rem;
  background: conic-gradient(from 0deg, var(--primary), #5aa6a2, #9c8cc8, var(--accent), var(--primary));
  filter: blur(56px);
  opacity: 0.22;
  animation: rotate 16s linear infinite;
}
.dark .form-glow {
  opacity: 0.3;
}
@keyframes rotate {
  to {
    transform: rotate(360deg);
  }
}

.title-accent {
  background: linear-gradient(100deg, var(--primary-strong), var(--primary) 30%, #5aa6a2 50%, var(--accent) 70%, var(--primary-strong));
  background-size: 220% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  padding-bottom: 0.08em;
  animation: shimmer 8s linear infinite;
}
@keyframes shimmer {
  to {
    background-position: -220% 0;
  }
}

.icon-tile {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 0.9rem;
  color: var(--c);
  background: color-mix(in oklab, var(--c) 16%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in oklab, var(--c) 22%, transparent);
}

/* ---------- Tablar: sirpanuvchi "tabletka" ---------- */
.tabs {
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  padding: 0.3rem;
  border-radius: 1rem;
  background: var(--surface-2);
  box-shadow: inset 0 1px 2px rgb(0 0 0 / 0.06);
}
.dark .tabs {
  background: rgb(0 0 0 / 0.25);
  box-shadow: inset 0 0 0 1px rgb(255 255 255 / 0.05);
}
.tab-pill {
  position: absolute;
  top: 0.3rem;
  bottom: 0.3rem;
  left: 0.3rem;
  width: calc(50% - 0.3rem);
  border-radius: 0.75rem;
  background: var(--surface);
  box-shadow:
    0 1px 2px rgb(0 0 0 / 0.06),
    0 4px 14px -4px rgb(0 0 0 / 0.12);
  transition: transform 0.4s cubic-bezier(0.3, 1.3, 0.5, 1);
}
.dark .tab-pill {
  background: linear-gradient(160deg, #22322d, #18241f);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.06),
    0 6px 18px -6px rgb(0 0 0 / 0.6);
}
.tabs.is-register .tab-pill {
  transform: translateX(100%);
}
.tab {
  position: relative;
  z-index: 1;
  padding: 0.7rem 0.4rem;
  border-radius: 0.75rem;
  white-space: nowrap;
  font-size: clamp(0.85rem, 3.7vw, 0.95rem);
  font-weight: 700;
  color: var(--muted);
  transition: color 0.25s;
}
.tab:hover {
  color: var(--ink);
}
.tab.is-active {
  color: var(--ink);
}

.suggest-btn {
  font-weight: 700;
  color: var(--primary-strong);
  text-decoration: underline;
  text-underline-offset: 2px;
  word-break: break-all;
}
.suggest-btn:hover {
  color: var(--primary);
}

/* Ism maydoni: 0fr ↔ 1fr — balandlik silliq o'zgaradi */
.name-slot {
  display: grid;
  grid-template-rows: 0fr;
  opacity: 0;
  transition:
    grid-template-rows 0.4s cubic-bezier(0.2, 0.8, 0.2, 1),
    opacity 0.3s ease;
}
.name-slot.open {
  grid-template-rows: 1fr;
  opacity: 1;
}

.submit {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  box-shadow: 0 10px 30px -10px color-mix(in oklab, var(--primary) 70%, transparent);
}
.submit::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: -1;
  background: linear-gradient(110deg, transparent 30%, rgb(255 255 255 / 0.35) 50%, transparent 70%);
  transform: translateX(-120%);
  transition: transform 0.7s ease;
}
.submit:hover::after {
  transform: translateX(120%);
}

.swap-enter-active,
.swap-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}
.swap-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.swap-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.spin-enter-active,
.spin-leave-active {
  transition:
    transform 0.25s ease,
    opacity 0.25s ease;
}
.spin-enter-from {
  transform: rotate(-90deg) scale(0.6);
  opacity: 0;
}
.spin-leave-to {
  transform: rotate(90deg) scale(0.6);
  opacity: 0;
}

/* Paydo bo'lish */
.rise {
  animation: rise-in 0.7s cubic-bezier(0.2, 0.7, 0.2, 1) backwards;
  animation-delay: var(--d, 0ms);
}
@keyframes rise-in {
  from {
    opacity: 0;
    transform: translateY(16px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .form-glow,
  .title-accent,
  .rise {
    animation: none;
  }
  .name-slot,
  .tab-pill {
    transition: none;
  }
}
</style>
