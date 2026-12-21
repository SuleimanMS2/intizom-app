<script setup lang="ts">
import { LoaderCircle } from '@lucide/vue'
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, errorMessage } from '@/api/client'
import type { QazaPlan, QazaPrayer, QazaState } from '@/api/types'
import { groupNum, QAZA_PRAYERS, qazaDays, SKY } from '@/lib/qaza'
import CollapseBox from './CollapseBox.vue'

const props = defineProps<{ state: QazaState | null }>()
const emit = defineEmits<{ saved: [state: QazaState]; cancel: [] }>()
const { t } = useI18n()

const plan = props.state?.plan
const thisYear = new Date().getFullYear()
const years = Array.from({ length: thisYear - 1939 }, (_, i) => thisYear - i)
const monthNames = computed(() => t('qaza.monthNames').split(','))

const form = reactive({
  mode: (plan?.mode ?? 'calc') as QazaPlan['mode'],
  puberty_year: plan?.puberty_year ?? null as number | null,
  puberty_month: plan?.puberty_month ?? null as number | null,
  regular_year: plan?.regular_year ?? null as number | null,
  regular_month: plan?.regular_month ?? null as number | null,
  haid_days: plan?.haid_days ?? 0,
  nifas_days: plan?.nifas_days ?? 0,
  include_witr: plan?.include_witr ?? true,
})
const women = ref(!!(plan?.haid_days || plan?.nifas_days))
const counts = reactive<Record<QazaPrayer, number>>(
  Object.fromEntries(
    QAZA_PRAYERS.map((p) => [p, props.state?.items.find((i) => i.prayer === p)?.remaining ?? 0]),
  ) as Record<QazaPrayer, number>,
)
const busy = ref(false)
const error = ref('')

const days = computed(() =>
  qazaDays({ ...form, haid_days: women.value ? form.haid_days : 0, nifas_days: women.value ? form.nifas_days : 0 }),
)
const prayerCount = computed(() => (form.include_witr ? 6 : 5))
const ready = computed(() => !!form.puberty_year && !!form.regular_year)
const visiblePrayers = computed(() => QAZA_PRAYERS.filter((p) => p !== 'witr' || form.include_witr))
const name = (p: QazaPrayer) => (p === 'witr' ? t('qaza.witr') : t(`prayer.names.${p}`))

async function save() {
  error.value = ''
  busy.value = true
  try {
    const body = {
      ...form,
      haid_days: women.value ? Number(form.haid_days) || 0 : 0,
      nifas_days: women.value ? Number(form.nifas_days) || 0 : 0,
      counts: form.mode === 'manual' ? Object.fromEntries(visiblePrayers.value.map((p) => [p, Number(counts[p]) || 0])) : {},
    }
    const state = await api<QazaState>('/qaza/plan', {
      method: 'PUT',
      body,
      query: { tz: new Date().getTimezoneOffset() },
    })
    emit('saved', state)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form class="setup" @submit.prevent="save">
    <header class="mb-6">
      <h2 class="text-2xl font-extrabold tracking-tight">{{ t('qaza.setupTitle') }}</h2>
      <p class="mt-1.5 max-w-prose text-[15px] leading-relaxed text-muted">{{ t('qaza.setupLead') }}</p>
    </header>

    <!-- Sana bo'yicha: ikki nuqtali vaqt chizig'i -->
    <div v-if="form.mode === 'calc'" class="timeline">
      <fieldset class="step">
        <span class="dot" style="background: var(--accent)" aria-hidden="true" />
        <legend class="text-sm font-bold">{{ t('qaza.puberty') }}</legend>
        <div class="mt-2 grid grid-cols-[7.5rem_1fr] gap-2">
          <select v-model.number="form.puberty_year" class="field" required :aria-label="`${t('qaza.puberty')}: ${t('qaza.year')}`">
            <option :value="null" disabled>{{ t('qaza.year') }}</option>
            <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
          </select>
          <select v-model="form.puberty_month" class="field" :aria-label="`${t('qaza.puberty')}: ${t('qaza.month')}`">
            <option :value="null">{{ t('qaza.monthUnknown') }}</option>
            <option v-for="(m, i) in monthNames" :key="m" :value="i + 1">{{ m }}</option>
          </select>
        </div>
        <p class="mt-2 text-[13px] leading-snug text-muted">{{ t('qaza.pubertyHint') }}</p>
      </fieldset>

      <fieldset class="step">
        <span class="dot" style="background: var(--primary)" aria-hidden="true" />
        <legend class="text-sm font-bold">{{ t('qaza.regular') }}</legend>
        <div class="mt-2 grid grid-cols-[7.5rem_1fr] gap-2">
          <select v-model.number="form.regular_year" class="field" required :aria-label="`${t('qaza.regular')}: ${t('qaza.year')}`">
            <option :value="null" disabled>{{ t('qaza.year') }}</option>
            <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
          </select>
          <select v-model="form.regular_month" class="field" :aria-label="`${t('qaza.regular')}: ${t('qaza.month')}`">
            <option :value="null">{{ t('qaza.monthUnknown') }}</option>
            <option v-for="(m, i) in monthNames" :key="m" :value="i + 1">{{ m }}</option>
          </select>
        </div>
        <p class="mt-2 text-[13px] leading-snug text-muted">{{ t('qaza.regularHint') }}</p>
      </fieldset>
    </div>

    <!-- Qo'lda: har namoz uchun son -->
    <div v-else class="grid grid-cols-2 gap-2 sm:grid-cols-3">
      <p class="col-span-full mb-1 text-sm text-muted">{{ t('qaza.manualText') }}</p>
      <label v-for="p in visiblePrayers" :key="p" class="manual-cell" :style="{ '--sky': SKY[p] }">
        <span class="text-xs font-bold text-muted">{{ name(p) }}</span>
        <input v-model.number="counts[p]" type="number" min="0" max="100000" inputmode="numeric" class="w-full bg-transparent text-xl font-extrabold tabular-nums outline-none" />
      </label>
    </div>

    <!-- Qo'shimcha shartlar -->
    <div class="mt-6 space-y-1 border-t border-line pt-4">
      <label class="option">
        <input v-model="form.include_witr" type="checkbox" class="check" />
        <span>
          <span class="block font-semibold">{{ t('qaza.witrToggle') }}</span>
          <span class="block text-[13px] text-muted">{{ t('qaza.witrText') }}</span>
        </span>
      </label>
      <template v-if="form.mode === 'calc'">
        <label class="option">
          <input v-model="women" type="checkbox" class="check" />
          <span>
            <span class="block font-semibold">{{ t('qaza.women') }}</span>
            <span class="block text-[13px] text-muted">{{ t('qaza.womenText') }}</span>
          </span>
        </label>
        <CollapseBox :open="women">
          <div class="grid gap-3 pb-2 pl-9 pt-1 sm:grid-cols-2">
            <label class="block">
              <span class="mb-1 block text-[13px] font-semibold">{{ t('qaza.haid') }}</span>
              <input v-model.number="form.haid_days" type="number" min="0" max="15" inputmode="numeric" class="field" />
            </label>
            <label class="block">
              <span class="mb-1 block text-[13px] font-semibold">{{ t('qaza.nifas') }}</span>
              <input v-model.number="form.nifas_days" type="number" min="0" max="2000" inputmode="numeric" class="field" :placeholder="t('qaza.nifasHint')" />
            </label>
          </div>
        </CollapseBox>
      </template>
    </div>

    <!-- Natija oldindan -->
    <div v-if="form.mode === 'calc'" class="result" aria-live="polite">
      <template v-if="ready">
        <p class="text-3xl font-extrabold tracking-tight tabular-nums">{{ t('qaza.previewDays', { n: groupNum(days) }) }}</p>
        <p class="text-sm text-muted">{{ t('qaza.previewText', { n: groupNum(days), total: groupNum(days * prayerCount) }) }}</p>
      </template>
      <p v-else class="text-sm text-muted">{{ t('qaza.previewEmpty') }}</p>
    </div>

    <p v-if="error" class="mt-4 rounded-xl bg-danger-soft px-3 py-2 text-sm font-medium text-danger">{{ error }}</p>
    <p v-if="state?.plan" class="mt-4 text-[13px] text-muted">{{ t('qaza.keepNote') }}</p>

    <div class="mt-5 flex flex-wrap items-center gap-2">
      <button type="submit" class="btn btn-primary" :disabled="busy || (form.mode === 'calc' && !ready)">
        <LoaderCircle v-if="busy" class="size-4 animate-spin" />
        {{ form.mode === 'calc' ? t('qaza.save') : t('qaza.saveManual') }}
      </button>
      <button v-if="state?.plan" type="button" class="btn btn-ghost" @click="emit('cancel')">{{ t('qaza.cancel') }}</button>
      <button
        type="button"
        class="ml-auto text-sm font-semibold text-primary-strong underline decoration-dotted underline-offset-4"
        @click="form.mode = form.mode === 'calc' ? 'manual' : 'calc'"
      >
        {{ form.mode === 'calc' ? t('qaza.manual') : t('qaza.calc') }}
      </button>
    </div>
  </form>
</template>

<style scoped>
.timeline {
  position: relative;
  display: grid;
  gap: 1.5rem;
  padding-left: 1.75rem;
}
/* Balog'atdan muntazam o'qishgacha — qazo davri chizig'i */
.timeline::before {
  content: '';
  position: absolute;
  left: 0.4rem;
  top: 0.55rem;
  bottom: 3.2rem;
  width: 2px;
  border-radius: 2px;
  background: linear-gradient(var(--accent), var(--primary));
  opacity: 0.55;
}
.step {
  position: relative;
}
.dot {
  position: absolute;
  left: -1.75rem;
  top: 0.2rem;
  width: 0.95rem;
  height: 0.95rem;
  border-radius: 9999px;
  box-shadow: 0 0 0 4px var(--bg);
}
.option {
  display: flex;
  gap: 0.75rem;
  align-items: flex-start;
  padding: 0.6rem 0;
  cursor: pointer;
}
.check {
  margin-top: 0.2rem;
  width: 1.15rem;
  height: 1.15rem;
  flex-shrink: 0;
  accent-color: var(--primary);
}
.manual-cell {
  display: block;
  padding: 0.6rem 0.8rem 0.5rem;
  border-radius: 0.9rem;
  background: var(--surface);
  border: 1px solid var(--line);
  border-left: 4px solid var(--sky);
}
.result {
  margin-top: 1.25rem;
  padding: 1rem 1.1rem;
  border-radius: 1rem;
  background: repeating-linear-gradient(135deg, transparent 0 10px, color-mix(in oklab, var(--line) 45%, transparent) 10px 11px), var(--surface-2);
}
</style>
