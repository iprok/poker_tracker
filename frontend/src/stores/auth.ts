import { ref } from 'vue'
import { defineStore } from 'pinia'
import { ApiError } from '@/services/http'
import { authService } from '@/services/authService'
import type { CurrentUser, DevUser } from '@/types/api'
import { resetAll } from './registry'

export type AuthStatus = 'unknown' | 'authenticated' | 'anonymous' | 'error'

export const useAuthStore = defineStore('auth', () => {
  const status = ref<AuthStatus>('unknown')
  const user = ref<CurrentUser | null>(null)
  const error = ref<ApiError | null>(null)
  let memo: Promise<void> | null = null
  // Растёт при markAnonymous/devLogin: поздний ответ me() не должен перезаписать новое состояние
  let epoch = 0

  async function load(): Promise<void> {
    const started = epoch
    try {
      const me = await authService.me()
      if (started !== epoch) return
      user.value = me
      error.value = null
      status.value = 'authenticated'
    } catch (e) {
      if (started !== epoch) return
      user.value = null
      if (e instanceof ApiError && e.status === 401) {
        error.value = null
        status.value = 'anonymous'
      } else {
        error.value = e instanceof ApiError ? e : new ApiError(0, 'network_error', String(e))
        status.value = 'error'
        memo = null
      }
    }
  }

  function ensureLoaded(): Promise<void> {
    if (status.value === 'authenticated' || status.value === 'anonymous') return Promise.resolve()
    memo ??= load()
    return memo
  }

  async function devLogin(devUser: DevUser): Promise<void> {
    const me = await authService.devLogin(devUser)
    epoch++
    resetAll()
    user.value = me
    error.value = null
    status.value = 'authenticated'
  }

  function markAnonymous(): void {
    epoch++
    error.value = null
    user.value = null
    status.value = 'anonymous'
    memo = null
    resetAll()
  }

  /**
   * Локальное состояние чистим, только если сервер подтвердил выход (204) или сессии уже нет (401):
   * httpOnly-cookie клиент удалить сам не может, притворяться вышедшим нельзя.
   */
  async function logout(): Promise<void> {
    try {
      await authService.logout()
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 401)) throw e
    }
    markAnonymous()
  }

  return { status, user, error, ensureLoaded, devLogin, logout, markAnonymous }
})
