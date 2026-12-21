<script setup lang="ts">
/**
 * Profil: qo'shimcha bo'limlarni (Statistika, Moliya) menyuga qo'shish yoki olib tashlash.
 * Yangi foydalanuvchida ikkalasi ham o'chiq — ilova birinchi kunda sodda ko'rinsin.
 */
import { ChartColumn, ChevronRight, LoaderCircle, Wallet } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { errorMessage } from '@/api/client'
import { colorOf } from '@/lib/habits'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useUi } from '@/stores/ui'

const auth = useAuth()
const cfg = useConfig()
const ui = useUi()
const { t } = useI18n()

type Pref = 'show_stats' | 'show_finance'
const ITEMS = [
  { pref: 'show_stats' as Pref, feature: 'stats' as const, to: '/stats', icon: ChartColumn, color: 'rose', title: 'nav.stats', text: 'profile.statsText' },
  { pref: 'show_finance' as Pref, feature: 'finance' as const, to: '/finance', icon: Wallet, color: 'peach', title: 'nav.finance', text: 'profile.financeText' },
]
// Admin butunlay o'chirgan bo'lim bu yerda ham ko'rinmaydi
const items = computed(() => ITEMS.filter((i) => cfg.config.features[i.feature]))
const busy = ref<Pref | null>(null)

async function toggle(pref: Pref, title: string) {
  const on = !auth.user?.[pref]
  busy.value = pref
  try {
    await auth.update({ [pref]: on })
    ui.toast(t(on ? 'profile.sectionOn' : 'profile.sectionOff', { name: t(title) }))
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    busy.value = null
  }
}
</script>

<template>
  <section v-if="items.length" id="sections" class="card scroll-mt-6 overflow-hidden">
    <div class="p-5 pb-3">
      <p class="font-bold">{{ t('profile.sections') }}</p>
      <p class="mt-0.5 text-sm text-muted">{{ t('profile.sectionsText') }}</p>
    </div>
    <ul class="divide-y divide-line border-t border-line">
      <li v-for="i in items" :key="i.pref" class="flex items-center gap-4 px-5 py-4" :style="{ '--c': colorOf(i.color) }">
        <span class="sec-ico" :class="{ on: auth.user?.[i.pref] }"><component :is="i.icon" class="size-5" /></span>
        <div class="min-w-0 flex-1">
          <p :id="`sec-${i.pref}`" class="font-semibold">{{ t(i.title) }}</p>
          <p class="text-sm text-muted">{{ t(i.text) }}</p>
          <Transition name="open-link">
            <RouterLink v-if="auth.user?.[i.pref]" :to="i.to" class="mt-1 inline-flex items-center gap-0.5 text-sm font-bold text-primary-strong hover:underline">
              {{ t('profile.sectionOpen') }} <ChevronRight class="size-4" />
            </RouterLink>
          </Transition>
        </div>
        <button
          role="switch"
          :aria-checked="!!auth.user?.[i.pref]"
          :aria-labelledby="`sec-${i.pref}`"
          class="relative h-7 w-12 shrink-0 rounded-full transition-colors duration-200 disabled:opacity-60"
          :class="auth.user?.[i.pref] ? 'bg-primary' : 'bg-line'"
          :disabled="busy === i.pref"
          @click="toggle(i.pref, i.title)"
        >
          <span
            class="absolute top-0.5 left-0.5 grid size-6 place-items-center rounded-full bg-white shadow transition-transform duration-200"
            :class="auth.user?.[i.pref] ? 'translate-x-5' : ''"
          >
            <LoaderCircle v-if="busy === i.pref" class="size-3.5 animate-spin text-muted" />
          </span>
        </button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.sec-ico {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 1rem;
  color: var(--muted);
  background: var(--surface-2);
  transition:
    color 0.3s,
    background-color 0.3s,
    transform 0.4s cubic-bezier(0.3, 1.6, 0.5, 1);
}
.sec-ico.on {
  color: var(--c);
  background: color-mix(in oklab, var(--c) 16%, var(--surface));
  transform: rotate(-6deg) scale(1.05);
}
.open-link-enter-active,
.open-link-leave-active {
  transition:
    opacity 0.25s ease,
    transform 0.25s ease;
}
.open-link-enter-from,
.open-link-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
/* Profilga #sections bilan kelinganda karta bir lahza yonib turadi */
#sections:target {
  animation: glow 1.8s ease 0.4s;
}
@keyframes glow {
  0%,
  60% {
    box-shadow: 0 0 0 3px color-mix(in oklab, var(--primary) 45%, transparent);
  }
}
</style>
