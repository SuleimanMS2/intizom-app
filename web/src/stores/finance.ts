import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { api } from '@/api/client'
import type { FinanceCategory, FinanceKind } from '@/api/types'
import { useAuth } from './auth'

/** Moliya kategoriyalari (bir marta yuklanadi, sahifa va oyna birgalikda ishlatadi) */
export const useFinance = defineStore('finance', () => {
  const categories = ref<FinanceCategory[]>([])
  const loaded = ref(false)
  let pending: Promise<void> | null = null

  function load(force = false): Promise<void> {
    if (loaded.value && !force) return Promise.resolve()
    pending ??= api<FinanceCategory[]>('/finance/categories')
      .then((rows) => {
        categories.value = rows
        loaded.value = true
      })
      .finally(() => (pending = null))
    return pending
  }

  const byId = computed(() => new Map(categories.value.map((c) => [c.id, c])))
  const active = (kind: FinanceKind) => categories.value.filter((c) => c.kind === kind && !c.archived)

  async function create(body: { kind: FinanceKind; name: string; icon: string; color: string }) {
    const c = await api<FinanceCategory>('/finance/categories', {
      method: 'POST',
      body,
    })
    categories.value.push(c)
    return c
  }

  async function setArchived(id: number, archived: boolean) {
    const c = archived
      ? (await api<null>(`/finance/categories/${id}`, { method: 'DELETE' }), { ...byId.value.get(id)!, archived: true })
      : await api<FinanceCategory>(`/finance/categories/${id}`, {
          method: 'PATCH',
          body: { archived: false },
        })
    categories.value = categories.value.map((x) => (x.id === id ? c : x))
  }

  function reset() {
    categories.value = []
    loaded.value = false
  }

  // Boshqa hisobga kirilsa — eski foydalanuvchining kategoriyalari qolmasin
  watch(
    () => useAuth().user?.id,
    () => reset(),
  )

  return { categories, loaded, load, byId, active, create, setArchived, reset }
})
