import { http } from './http'
import type { TournamentEnvelope } from '@/types/api'

/**
 * Турнир и стадия, для которых открыто подтверждение. Одно действие на разных стадиях
 * значит разное («выйти» до рассадки — отмена регистрации, после — вылет с местом),
 * поэтому при несовпадении сервер ничего не пишет и возвращает 409.
 */
export interface TournamentTarget {
  tournament_id: number
  stage: 'registration' | 'running'
}

async function post(path: string, target?: TournamentTarget): Promise<TournamentEnvelope> {
  const { data } = await http.post<TournamentEnvelope>(`/tournament/${path}`, target)
  return data
}

export const tournamentControlService = {
  async current(): Promise<TournamentEnvelope> {
    const { data } = await http.get<TournamentEnvelope>('/tournament')
    return data
  },
  start: () => post('start'),
  join: (target: TournamentTarget) => post('join', target),
  leave: (target: TournamentTarget) => post('leave', target),
  shuffle: (target: TournamentTarget) => post('shuffle', target),
  kick: (telegramId: number, target: TournamentTarget) => post(`kick/${telegramId}`, target),
  end: (target: TournamentTarget) => post('end', target),
}
