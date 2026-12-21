import { http } from './http'
import type { GameEnvelope } from '@/types/api'

/**
 * `gameId` — игра, для которой открыто подтверждение: если она уже сменилась, сервер вернёт 409.
 * `operationId` — один на открытие подтверждения: повтор после потерянного ответа не запишет
 * действие второй раз.
 */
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
  async buyin(gameId: number, count: number, operationId: string): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/buyin', {
      game_id: gameId,
      count,
      operation_id: operationId,
    })
    return data
  },

  async quit(gameId: number, chips: number, operationId: string): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/quit', {
      game_id: gameId,
      chips,
      operation_id: operationId,
    })
    return data
  },

  async ludoman(gameId: number, chips: number, operationId: string): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/ludoman', {
      game_id: gameId,
      chips,
      operation_id: operationId,
    })
    return data
  },

  async end(gameId: number): Promise<GameEnvelope> {
    const { data } = await http.post<GameEnvelope>('/game/end', { game_id: gameId })
    return data
  },
}
