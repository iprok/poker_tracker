import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { ApiError } from '@/services/http'
import { useAuthStore } from '../auth'

vi.mock('@/services/authService', () => ({
  authService: { me: vi.fn(), devLogin: vi.fn(), logout: vi.fn(), config: vi.fn() },
}))
const { authService } = await import('@/services/authService')
const user = { telegram_id: 9_000_000_000_001, name: 'Dev1', username: null }

describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('becomes anonymous on 401 and loads only once', async () => {
    vi.mocked(authService.me).mockRejectedValue(new ApiError(401, 'auth.unauthenticated', 'x'))
    const auth = useAuthStore()
    await Promise.all([auth.ensureLoaded(), auth.ensureLoaded()])
    expect(auth.status).toBe('anonymous')
    expect(authService.me).toHaveBeenCalledTimes(1)
  })

  it('reports network errors as error and retries next time', async () => {
    vi.mocked(authService.me)
      .mockRejectedValueOnce(new ApiError(0, 'network_error', 'x'))
      .mockResolvedValueOnce(user)
    const auth = useAuthStore()
    await auth.ensureLoaded()
    expect(auth.status).toBe('error')
    await auth.ensureLoaded()
    expect(auth.status).toBe('authenticated')
  })

  it('logs in as a dev user', async () => {
    vi.mocked(authService.devLogin).mockResolvedValue(user)
    const auth = useAuthStore()
    await auth.devLogin('dev1')
    expect(authService.devLogin).toHaveBeenCalledWith('dev1')
    expect(auth.user?.name).toBe('Dev1')
  })

  it('keeps the session when logout fails on the network', async () => {
    vi.mocked(authService.devLogin).mockResolvedValue(user)
    vi.mocked(authService.logout).mockRejectedValue(new ApiError(0, 'network_error', 'x'))
    const auth = useAuthStore()
    await auth.devLogin('dev1')
    await expect(auth.logout()).rejects.toBeInstanceOf(ApiError)
    expect(auth.status).toBe('authenticated')
  })

  it('treats 401 on logout as already logged out', async () => {
    vi.mocked(authService.logout).mockRejectedValue(new ApiError(401, 'auth.unauthenticated', 'x'))
    const auth = useAuthStore()
    await auth.logout()
    expect(auth.status).toBe('anonymous')
  })
})
