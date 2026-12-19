import { http } from './http'
import type { TournamentEnvelope } from '@/types/api'

async function post(path: string): Promise<TournamentEnvelope> {
  const { data } = await http.post<TournamentEnvelope>(`/tournament/${path}`)
  return data
}

export const tournamentControlService = {
  async current(): Promise<TournamentEnvelope> {
    const { data } = await http.get<TournamentEnvelope>('/tournament')
    return data
  },
  start: () => post('start'),
  join: () => post('join'),
  leave: () => post('leave'),
  shuffle: () => post('shuffle'),
  kick: (telegramId: number) => post(`kick/${telegramId}`),
  end: () => post('end'),
}
