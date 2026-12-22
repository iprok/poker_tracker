import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import type { ClubStats } from '@/types/club'
import { useClubStore } from '../club'

vi.mock('@/services/clubService', () => ({ clubService: { get: vi.fn() } }))
const { clubService } = await import('@/services/clubService')

const stats = (games: number[]): ClubStats =>
  ({
    currency: 'EUR',
    players: games.map((g, i) => ({ user_id: i, name: `P${i}`, games: g })),
  }) as unknown as ClubStats

describe('club store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('filters players by the minimum number of games', async () => {
    vi.mocked(clubService.get).mockResolvedValue(stats([3, 10, 15]))
    const club = useClubStore()
    await club.load()
    expect(club.players.map((p) => p.games)).toEqual([10, 15])
    club.minGames = '1'
    expect(club.players).toHaveLength(3)
  })

  it('reloads for a new period and ignores a late answer for the old one', async () => {
    let late!: (v: ClubStats) => void
    vi.mocked(clubService.get)
      .mockReturnValueOnce(new Promise((r) => (late = r)))
      .mockResolvedValueOnce(stats([20]))
    const club = useClubStore()
    const first = club.load()
    club.preset = 'year'
    await nextTick()
    await vi.waitFor(() => expect(club.stats?.players).toHaveLength(1))
    expect(vi.mocked(clubService.get).mock.calls[1][0]).toEqual({
      from: `${new Date().getFullYear()}-01-01`,
      to: null,
    })
    late(stats([20, 20, 20]))
    await first
    expect(club.stats?.players).toHaveLength(1)
  })
})
