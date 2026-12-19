import { http } from './http'
import type { GameEnvelope } from '@/types/api'

export const gameService = {
  async current(): Promise<GameEnvelope> {
    const { data } = await http.get<GameEnvelope>('/game')
    return data
  },

  async start(): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/start')
    return data
  },

  /** `count` стандартных закупов одной записью. */
  async buyin(count = 1): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/buyin', { count })
    return data
  },

  async quit(chips: number): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/quit', { chips })
    return data
  },

  async ludoman(chips: number): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/ludoman', { chips })
    return data
  },

  async end(): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/end')
    return data
  },
}
