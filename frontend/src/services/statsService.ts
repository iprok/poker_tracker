import { http, ApiError } from './http'
import type { MyTournamentResult, PlayerAction, UserInfo } from '@/types/api'

export const statsService = {
  async users(): Promise<UserInfo[]> {
    const { data } = await http.get<{ users: UserInfo[] }>('/users')
    return data.users
  },

  /** История игрока; 404 (действий нет) и 403 (статистика скрыта) — пустой список, а не ошибка экрана. */
  async actions(userId: number): Promise<PlayerAction[]> {
    try {
      const { data } = await http.get<{ actions: PlayerAction[] }>(`/stats/${userId}/actions`)
      return data.actions
    } catch (e) {
      if (e instanceof ApiError && (e.status === 404 || e.status === 403)) return []
      throw e
    }
  },

  /** Мои завершённые турниры, новые первыми. */
  async myTournaments(): Promise<MyTournamentResult[]> {
    const { data } = await http.get<{ tournaments: MyTournamentResult[] }>('/stats/me/tournaments')
    return data.tournaments
  },
}
