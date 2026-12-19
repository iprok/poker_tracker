import { http } from './http'
import type { AuthConfig, CurrentUser, DevUser } from '@/types/api'

export const authService = {
  async me(): Promise<CurrentUser> {
    const { data } = await http.get<CurrentUser>('/auth/me')
    return data
  },

  async config(): Promise<AuthConfig> {
    const { data } = await http.get<AuthConfig>('/auth/config')
    return data
  },

  async devLogin(user: DevUser): Promise<CurrentUser> {
    const { data } = await http.post<CurrentUser>('/auth/dev-login', { user })
    return data
  },

  async logout(): Promise<void> {
    await http.post('/auth/logout')
  },

  /** Вход — полная навигация, не XHR. `appPath` — путь внутри приложения, уже прошедший safeRedirect. */
  loginUrl(appPath: string): string {
    const redirect = `${import.meta.env.BASE_URL}${appPath.replace(/^\//, '')}`
    return `/api/auth/telegram/start?redirect=${encodeURIComponent(redirect)}`
  },
}
