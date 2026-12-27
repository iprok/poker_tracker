import { describe, expect, it } from 'vitest'
import type { TournamentParticipant } from '@/types/api'
import { eliminated, seating, sortParticipants } from '../tournament'

function p(
  id: number,
  status: TournamentParticipant['status'],
  extra: Partial<TournamentParticipant> = {},
): TournamentParticipant {
  return {
    player_id: id,
    telegram_id: 1000 + id,
    username: null,
    name: `P${id}`,
    rank: null,
    table_number: null,
    position_number: null,
    duration_seconds: null,
    created_at: `2026-12-18T10:0${id}:00Z`,
    ended_at: null,
    status,
    ...extra,
  }
}

describe('seating', () => {
  it('groups players still in the game by table and seat', () => {
    const list = [
      p(1, 'Active', { table_number: 2, position_number: 1 }),
      p(2, 'Active', { table_number: 1, position_number: 2 }),
      p(3, 'Eliminated', { table_number: 1, position_number: 1, rank: 3 }),
      p(4, 'Active', { table_number: 1, position_number: 1 }),
    ]
    expect(seating(list).map((t) => [t.table, t.players.map((x) => x.player_id)])).toEqual([
      [1, [4, 2]],
      [2, [1]],
    ])
  })
})

describe('eliminated and sorting', () => {
  const list = [
    p(1, 'Eliminated', { rank: 3 }),
    p(2, 'Active'),
    p(3, 'Eliminated', { rank: 1 }),
    p(4, 'Registered'),
  ]

  it('lists places from the best', () => {
    expect(eliminated(list).map((x) => x.rank)).toEqual([1, 3])
  })

  it('puts ranked players first, then by registration time', () => {
    expect(sortParticipants(list).map((x) => x.player_id)).toEqual([3, 1, 2, 4])
  })
})
