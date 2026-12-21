<script setup lang="ts">
import { ChartColumn, MessageSquareHeart, Moon, NotebookPen, ShieldCheck, Sprout, Sun, SunMedium, Timer, UserRound, Wallet } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import AnnouncementBar from '@/components/AnnouncementBar.vue'
import AppLogo from '@/components/AppLogo.vue'
import FeedbackDialog from '@/components/FeedbackDialog.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import QuickNoteButton from '@/components/QuickNoteButton.vue'
import TipCarousel from '@/components/TipCarousel.vue'
import { useAuth } from '@/stores/auth'
import { useConfig } from '@/stores/config'
import { useFocus } from '@/stores/focus'
import { useUi } from '@/stores/ui'

const route = useRoute()
const auth = useAuth()
const ui = useUi()
const { t } = useI18n()

const cfg = useConfig()
const feedbackOpen = ref(false)

const ALL = [
  { name: 'today', to: '/', label: 'nav.today', icon: SunMedium },
  { name: 'habits', to: '/habits', label: 'nav.habits', icon: Sprout },
  { name: 'focus', to: '/focus', label: 'nav.focus', icon: Timer, feature: 'timer' as const },
  { name: 'finance', to: '/finance', label: 'nav.finance', icon: Wallet, feature: 'finance' as const, pref: 'show_finance' as const },
  { name: 'notes', to: '/notes', label: 'nav.notes', icon: NotebookPen, feature: 'notes' as const },
  { name: 'stats', to: '/stats', label: 'nav.stats', icon: ChartColumn, feature: 'stats' as const, pref: 'show_stats' as const },
  { name: 'profile', to: '/profile', label: 'nav.profile', icon: UserRound },
]
// Admin o'chirgan va foydalanuvchi profilda yoqmagan bo'limlar menyuda ko'rinmaydi
const nav = computed(() =>
  ALL.filter((i) => (!i.feature || cfg.config.features[i.feature]) && (!i.pref || !!auth.user?.[i.pref])),
)
// Kompyuterdagi chap panel: administratorga "Admin" bandi ham
const sideNav = computed(() =>
  auth.user?.is_admin ? [...nav.value, { name: 'admin', to: '/admin', label: 'nav.admin', icon: ShieldCheck }] : nav.value,
)
const isActive = (name: string) => route.name === name || (name === 'notes' && route.name === 'note')
// Taymer ishlayotganida "Fokus" bandida qolgan vaqt ko'rinadi
const focus = useFocus()
const label = (item: { name: string; label: string }) =>
  item.name === 'focus' && focus.running && route.name !== 'focus' ? focus.clock : t(item.label)
// Tezkor qayd tugmasi: "Qoralama" yoqilgan bo'lsa, qayd muharriridan tashqari hamma sahifada
const showQuickNote = computed(() => cfg.config.features.notes && route.name !== 'note')
const initial = computed(() => auth.user?.name?.trim()[0]?.toUpperCase() ?? '🙂')
</script>

<template>
  <div class="min-h-dvh">
    <!-- Kompyuter: chap panel -->
    <aside class="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-line bg-surface/70 px-4 py-6 backdrop-blur lg:flex">
      <RouterLink to="/" class="px-2"><AppLogo /></RouterLink>

      <nav class="mt-8 space-y-1" :aria-label="t('nav.mainMenu')">
        <RouterLink
          v-for="item in sideNav"
          :key="item.name"
          :to="item.to"
          class="flex items-center gap-3 rounded-xl px-3 py-2.5 font-semibold transition-colors"
          :class="isActive(item.name) ? 'bg-primary-soft text-primary-strong' : 'text-muted hover:bg-surface-2 hover:text-ink'"
        >
          <component :is="item.icon" class="size-5" />
          <span class="tabular-nums">{{ label(item) }}</span>
        </RouterLink>
      </nav>

      <div class="mt-auto space-y-3">
        <button
          class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-semibold text-muted transition-colors hover:bg-surface-2 hover:text-ink"
          @click="feedbackOpen = true"
        >
          <MessageSquareHeart class="size-5" /> {{ t('feedback.open') }}
        </button>
        <TipCarousel />
        <LanguageSwitch compact class="w-full justify-between [&>button]:flex-1" />
        <div class="flex items-center gap-2 rounded-2xl px-2 py-1">
          <RouterLink to="/profile" class="flex min-w-0 flex-1 items-center gap-2.5">
            <span class="grid size-9 shrink-0 place-items-center rounded-full bg-primary-soft font-bold text-primary-strong">
              {{ initial }}
            </span>
            <span class="truncate text-sm font-semibold">{{ auth.user?.name }}</span>
          </RouterLink>
          <button
            class="icon-btn"
            :aria-label="ui.dark ? t('theme.toLight') : t('theme.toDark')"
            :title="ui.dark ? t('theme.toLight') : t('theme.toDark')"
            @click="ui.setDark(!ui.dark)"
          >
            <Sun v-if="ui.dark" class="size-5" />
            <Moon v-else class="size-5" />
          </button>
        </div>
      </div>
    </aside>

    <main class="px-4 pb-40 pt-5 sm:px-6 sm:pt-8 lg:ml-64 lg:px-10 lg:pb-28">
      <div class="mx-auto" :class="ui.wide ? 'max-w-[110rem]' : 'max-w-3xl'">
        <AnnouncementBar />
        <RouterView v-slot="{ Component }">
          <Transition name="page" mode="out-in">
            <component :is="Component" />
          </Transition>
        </RouterView>
      </div>
    </main>

    <!-- Telefon: pastki menyu -->
    <nav
      class="pb-safe fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface/90 backdrop-blur-lg lg:hidden"
      :aria-label="t('nav.mainMenu')"
    >
      <div class="mx-auto grid max-w-lg px-1 pt-1.5" :style="{ gridTemplateColumns: `repeat(${nav.length}, minmax(0, 1fr))` }">
        <RouterLink
          v-for="item in nav"
          :key="item.name"
          :to="item.to"
          class="flex min-w-0 flex-col items-center gap-1 rounded-xl py-1.5 font-semibold transition-colors"
          :class="[isActive(item.name) ? 'text-primary-strong' : 'text-muted', nav.length > 5 ? 'text-[10px]' : 'text-[11px]']"
        >
          <span
            class="grid h-8 place-items-center rounded-full transition-colors"
            :class="[isActive(item.name) ? 'bg-primary-soft' : '', nav.length > 5 ? 'w-12' : 'w-14']"
          >
            <component :is="item.icon" class="size-5" />
          </span>
          <span class="max-w-full truncate px-0.5 tabular-nums">{{ label(item) }}</span>
        </RouterLink>
      </div>
    </nav>

    <Transition name="fade">
      <QuickNoteButton v-if="showQuickNote" />
    </Transition>

    <FeedbackDialog :open="feedbackOpen" @close="feedbackOpen = false" />
  </div>
</template>
