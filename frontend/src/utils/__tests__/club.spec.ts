import { describe, expect, it } from 'vitest'
import type { ClubPlayer } from '@/types/club'
import { barShare, buildTops, monthLabel } from '../club'

const player = (id: number, pl: number, extra: Partial<ClubPlayer> = {}): ClubPlayer => ({
  user_id: id,
  name: `P${id}`,
  games: 20,
  evenings: 20,
  buyin_count: 10,
  quit_count: 5,
  buyin_sum: 10,
  quit_sum: 10 + pl,
  pl,
  roi: pl * 10,
  win_rate: 50,
  buyin_per_game: 0.5,
  ...extra,
})

describe('buildTops', () => {
  const tops = Object.fromEntries(
    buildTops(
      [player(1, 5), player(2, -3), player(3, 0), player(4, 9, { buyin_count: 40 })],
      'EUR',
    ).map((t) => [t.key, t]),
  )

  it('keeps winners and losers apart', () => {
    expect(tops.profit.rows.map((r) => r.player.user_id)).toEqual([4, 1])
    expect(tops.loss.rows.map((r) => r.player.user_id)).toEqual([2])
    expect(tops.loss.rows[0].value).toBe(3)
  })

  it('counts operations as buy-ins plus quits', () => {
    expect(tops.operations.rows[0]).toMatchObject({ value: 45, label: '45', hint: '40+5' })
  })
})

describe('chart helpers', () => {
  it('scales bars and clamps', () => {
    expect([barShare(5, 10), barShare(20, 10), barShare(-1, 10), barShare(3, 0)]).toEqual([
      50, 100, 0, 0,
    ])
  })

  it('shows the year on January and on the first month', () => {
    expect(monthLabel('2025-11', 0)).toEqual({ short: 'ноя', year: '2025' })
    expect(monthLabel('2025-12', 1)).toEqual({ short: 'дек', year: null })
    expect(monthLabel('2026-01', 2)).toEqual({ short: 'янв', year: '2026' })
  })
})
