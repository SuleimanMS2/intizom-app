import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, ApiError, getToken, setToken } from '@/api/client'
import type { AuthResponse, User } from '@/api/types'
import { rescheduleAll } from '@/lib/notify'

export const useAuth = defineStore('auth', () => {
  const token = ref<string | null>(getToken())
  const user = ref<User | null>(null)
  const ready = ref(false)
  const isAuthed = computed(() => !!token.value)

  async function init() {
    if (token.value && !user.value) {
      try {
        user.value = await api<User>('/auth/me')
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) logout()
      }
    }
    ready.value = true
  }

  function apply(res: AuthResponse) {
    setToken(res.access_token)
    token.value = res.access_token
    user.value = res.user
    void rescheduleAll()
  }

  async function login(email: string, password: string) {
    apply(await api<AuthResponse>('/auth/login', { method: 'POST', body: { email, password } }))
  }

  async function register(name: string, email: string, password: string) {
    apply(
      await api<AuthResponse>('/auth/register', {
        method: 'POST',
        body: { name, email, password },
      }),
    )
  }

  async function update(patch: Partial<Pick<User, 'name' | 'identity' | 'prayer_mode' | 'region' | 'show_stats' | 'show_finance'>>) {
    user.value = await api<User>('/auth/me', { method: 'PATCH', body: patch })
  }

  function logout() {
    setToken(null)
    token.value = null
    user.value = null
    // Telefonda shu hisobning eslatmalari qolmasin
    void rescheduleAll()
  }

  return { token, user, ready, isAuthed, init, login, register, update, logout }
})
