import { http } from './http'
import type { Tournament, TournamentDetail } from '@/types/api'

export const tournamentsService = {
  async list(): Promise<Tournament[]> {
    const { data } = await http.get<Tournament[]>('/tournaments')
    return data
  },

  async detail(id: number): Promise<TournamentDetail> {
    const { data } = await http.get<TournamentDetail>(`/tournaments/${id}`)
    return data
  },
}
