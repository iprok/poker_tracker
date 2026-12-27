import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError } from '@/services/http'
import { routes } from '../routes'
import { createAuthGuard } from '../authGuard'

vi.mock('@/services/authService', () => ({
  authService: { me: vi.fn(), devLogin: vi.fn(), logout: vi.fn(), config: vi.fn() },
}))
const { authService } = await import('@/services/authService')

function makeRouter() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  router.beforeEach(createAuthGuard(router))
  return router
}

describe('auth guard', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('sends guests to login with the page they wanted', async () => {
    vi.mocked(authService.me).mockRejectedValue(new ApiError(401, 'auth.unauthenticated', 'x'))
    const router = makeRouter()
    await router.push('/stats')
    expect(router.currentRoute.value.fullPath).toBe('/login?redirect=/stats')
  })

  it('keeps logged-in users away from the login page', async () => {
    vi.mocked(authService.me).mockResolvedValue({ telegram_id: 1, name: 'A', username: null })
    const router = makeRouter()
    await router.push('/login')
    expect(router.currentRoute.value.path).toBe('/')
  })
})
