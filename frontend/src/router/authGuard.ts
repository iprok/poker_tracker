import type { NavigationGuard, Router } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { loginLocation } from '@/utils/safeRedirect'

export function createAuthGuard(router: Router): NavigationGuard {
  return async (to) => {
    const auth = useAuthStore()
    await auth.ensureLoaded()

    // Ошибка сети — не logout: App.vue покажет экран с «Повторить»
    if (auth.status === 'error') return true

    if (to.meta.requiresAuth && auth.status === 'anonymous') {
      return loginLocation(to.fullPath, router)
    }
    if (to.meta.guestOnly && auth.status === 'authenticated') return '/'
    return true
  }
}
