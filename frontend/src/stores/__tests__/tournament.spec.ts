import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { ApiError } from '@/services/http'
import type { TournamentEnvelope, TournamentParticipant } from '@/types/api'
import { errorText } from '@/utils/errorMessages'
import { useTournamentStore } from '../tournament'

vi.mock('@/services/tournamentControlService', () => ({
  tournamentControlService: {
    current: vi.fn(),
    start: vi.fn(),
    join: vi.fn(),
    leave: vi.fn(),
    shuffle: vi.fn(),
    kick: vi.fn(),
    end: vi.fn(),
  },
}))
const { tournamentControlService: api } = await import('@/services/tournamentControlService')

const ME = 7
const entry = (
  telegramId: number,
  status: TournamentParticipant['status'],
): TournamentParticipant => ({
  player_id: telegramId,
  telegram_id: telegramId,
  username: null,
  name: `P${telegramId}`,
  rank: status === 'Eliminated' ? 2 : null,
  table_number: 1,
  position_number: 1,
  duration_seconds: null,
  created_at: '2026-12-18T10:00:00Z',
  ended_at: null,
  status,
})
const envelope = (
  status: 'Pending' | 'Active',
  participants: TournamentParticipant[],
): TournamentEnvelope => ({
  me: { user_id: ME, can_act: true, is_admin: true },
  tournament: {
    id: 3,
    created_at: '2026-12-18T10:00:00Z',
    start_time: status === 'Active' ? '2026-12-18T10:05:00Z' : null,
    end_time: null,
    is_shuffled: status === 'Active',
    duration: null,
    status,
    winners: [],
    total_players: participants.length,
    participants,
  },
})

describe('tournament store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('finds my entry and who is still playing', async () => {
    vi.mocked(api.current).mockResolvedValue(
      envelope('Active', [entry(ME, 'Active'), entry(8, 'Eliminated'), entry(9, 'Active')]),
    )
    const store = useTournamentStore()
    await store.refresh()
    expect(store.myEntry?.telegram_id).toBe(ME)
    expect(store.inGame).toHaveLength(2)
    expect(store.running).toBe(true)
    expect(store.registrationOpen).toBe(false)
  })

  it('kicks by telegram id and refuses a kick without one', async () => {
    vi.mocked(api.kick).mockResolvedValue(envelope('Active', [entry(9, 'Eliminated')]))
    const store = useTournamentStore()
    const seen = { tournament_id: 3, stage: 'running' as const }
    await store.run('kick', seen, 9)
    expect(api.kick).toHaveBeenCalledWith(9, seen)
    await expect(store.run('kick', seen)).rejects.toThrow()
    expect(store.pending).toBeNull()
  })

  it('ignores a second tap while an action is in flight', async () => {
    let resolve!: (v: TournamentEnvelope) => void
    vi.mocked(api.join).mockReturnValue(new Promise((r) => (resolve = r)))
    const store = useTournamentStore()
    const seen = { tournament_id: 3, stage: 'registration' as const }
    const first = store.run('join', seen)
    await store.run('join', seen)
    resolve(envelope('Pending', [entry(ME, 'Registered')]))
    await first
    expect(api.join).toHaveBeenCalledTimes(1)
    expect(store.myEntry?.status).toBe('Registered')
  })

  it('remembers the tournament and stage on screen for confirmations', async () => {
    vi.mocked(api.current).mockResolvedValueOnce(envelope('Pending', [entry(ME, 'Registered')]))
    const store = useTournamentStore()
    expect(store.target).toBeNull()
    await store.refresh()
    expect(store.target).toEqual({ tournament_id: 3, stage: 'registration' })
    vi.mocked(api.current).mockResolvedValueOnce(envelope('Active', [entry(ME, 'Active')]))
    await store.refresh()
    expect(store.target).toEqual({ tournament_id: 3, stage: 'running' })
  })

  it('sends the remembered stage with leave, so a stale cancel is refused', async () => {
    vi.mocked(api.leave).mockRejectedValue(new ApiError(409, 'tournament_changed', 'x'))
    const store = useTournamentStore()
    const seen = { tournament_id: 3, stage: 'registration' as const }
    await expect(store.run('leave', seen)).rejects.toMatchObject({ code: 'tournament_changed' })
    expect(api.leave).toHaveBeenCalledWith(seen)
  })

  it('shows the rule text the server sends for tournament conflicts', () => {
    const rule = new ApiError(409, 'tournament_rule', 'Турнир уже начался. Регистрация закрыта.')
    expect(errorText(rule)).toBe('Турнир уже начался. Регистрация закрыта.')
    expect(errorText(new ApiError(403, 'not_admin', 'raw'))).toBe(
      'Действие доступно только администраторам',
    )
    expect(errorText(new ApiError(500, 'unknown', '<b>trace</b>'))).toBe('Что-то пошло не так')
  })
})
