import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { ApiError } from '@/services/http'
import type { GameEnvelope } from '@/types/api'
import { useGameStore } from '../game'

vi.mock('@/services/gameService', () => ({
  gameService: {
    current: vi.fn(),
    start: vi.fn(),
    buyin: vi.fn(),
    quit: vi.fn(),
    end: vi.fn(),
  },
}))
const { gameService } = await import('@/services/gameService')

const rules = {
  chip_count: 3000,
  chip_value: 1,
  currency: 'EUR',
  quit_step: 1500,
  max_buyins: 10,
  max_quit_chips: 60000,
}
const me = { user_id: 7, name: 'Dev1', can_act: true, is_admin: false }
const envelope = (
  players: GameEnvelope['game'] extends infer G
    ? G extends { players: infer P }
      ? P
      : never
    : never,
): GameEnvelope => ({
  rules,
  me,
  game: {
    id: 1,
    start_time: '2026-12-18T17:00:00Z',
    duration_seconds: 0,
    bank_chips: 0,
    bank_amount: 0,
    players,
    ludoman_chips: 0,
    ludoman_amount: 0,
  },
})
const target = { gameId: 1, operationId: 'op-1' }
const line = (userId: number, inGame: boolean, buyins: number) => ({
  user_id: userId,
  name: `P${userId}`,
  buyin_count: buyins,
  buyin_chips: buyins * 3000,
  buyin_amount: buyins,
  quit_count: inGame ? 0 : 1,
  quit_chips: 0,
  quit_amount: 0,
  balance: -buyins,
  in_game: inGame,
})

describe('game store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('derives my line and table counters', async () => {
    vi.mocked(gameService.current).mockResolvedValue(
      envelope([line(7, true, 2), line(8, false, 1)]),
    )
    const store = useGameStore()
    await store.refresh()
    expect(store.myLine?.buyin_count).toBe(2)
    expect(store.playersAtTable).toBe(1)
    expect(store.totalBuyins).toBe(3)
  })

  it('sends the quit amount and stores the answer', async () => {
    vi.mocked(gameService.quit).mockResolvedValue(envelope([line(7, false, 1)]))
    const store = useGameStore()
    await store.run('quit', 4500, target)
    expect(gameService.quit).toHaveBeenCalledWith(1, 4500, 'op-1')
    expect(store.myLine?.in_game).toBe(false)
    expect(store.pending).toBeNull()
  })

  it('sends the chosen number of buy-ins, at least one', async () => {
    vi.mocked(gameService.buyin).mockResolvedValue(envelope([line(7, true, 4)]))
    const store = useGameStore()
    await store.run('buyin', 3, target)
    await store.run('buyin', 0, { gameId: 1, operationId: 'op-2' })
    expect(vi.mocked(gameService.buyin).mock.calls).toEqual([
      [1, 3, 'op-1'],
      [1, 1, 'op-2'],
    ])
    expect(store.myLine?.buyin_count).toBe(4)
  })

  it('ignores a second tap while an action is in flight', async () => {
    let resolve!: (v: GameEnvelope) => void
    vi.mocked(gameService.buyin).mockReturnValue(new Promise((r) => (resolve = r)))
    const store = useGameStore()
    const first = store.run('buyin', 1, target)
    await store.run('buyin', 1, target)
    resolve(envelope([line(7, true, 1)]))
    await first
    expect(gameService.buyin).toHaveBeenCalledTimes(1)
  })

  it('does not let a poll started before an action overwrite its result', async () => {
    let resolvePoll!: (v: GameEnvelope) => void
    vi.mocked(gameService.current).mockReturnValue(new Promise((r) => (resolvePoll = r)))
    vi.mocked(gameService.buyin).mockResolvedValue(envelope([line(7, true, 2)]))
    const store = useGameStore()
    const poll = store.refresh()
    await store.run('buyin', 1, target)
    resolvePoll(envelope([line(7, true, 1)]))
    await poll
    expect(store.myLine?.buyin_count).toBe(2)
  })

  it('rethrows action errors and keeps the last state', async () => {
    vi.mocked(gameService.current).mockResolvedValue(envelope([]))
    vi.mocked(gameService.quit).mockRejectedValue(new ApiError(409, 'no_buyin', 'x'))
    const store = useGameStore()
    await store.refresh()
    await expect(store.run('quit', 0, target)).rejects.toMatchObject({ code: 'no_buyin' })
    expect(store.game?.id).toBe(1)
    expect(store.pending).toBeNull()
  })

  it('ends exactly the game the confirmation was opened for', async () => {
    vi.mocked(gameService.end).mockRejectedValue(new ApiError(409, 'game_changed', 'x'))
    const store = useGameStore()
    await expect(store.run('end', 0, { gameId: 15, operationId: 'op-1' })).rejects.toMatchObject({
      code: 'game_changed',
    })
    expect(gameService.end).toHaveBeenCalledWith(15)
  })

  it('keeps showing the table when a background poll fails', async () => {
    vi.mocked(gameService.current)
      .mockResolvedValueOnce(envelope([]))
      .mockRejectedValueOnce(new ApiError(0, 'network_error', 'x'))
    const store = useGameStore()
    await store.refresh()
    await store.refresh()
    expect(store.game).not.toBeNull()
    expect(store.error).toBeNull()
  })
})
