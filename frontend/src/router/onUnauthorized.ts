import type { Router } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { loginLocation } from '@/utils/safeRedirect'

export function createUnauthorizedHandler(router: Router): () => void {
  return () => {
    useAuthStore().markAnonymous()
    const current = router.currentRoute.value
    if (current.path === '/login') return
    void router.replace(loginLocation(current.fullPath, router))
  }
}
