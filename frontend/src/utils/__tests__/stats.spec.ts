import { describe, expect, it } from 'vitest'
import type { MyTournamentResult, PlayerAction } from '@/types/api'
import {
  calculateStats,
  calculateTournamentStats,
  cashRecords,
  cashWinStreak,
  earliestDay,
  gamesInPeriod,
  roiHistory,
  tournamentWinStreak,
} from '../stats'

const at = (day: string, hour = 20): number => new Date(`${day}T${hour}:00:00`).getTime() / 1000
const buyin = (game: number, day: string, amount = 1): PlayerAction => ({
  game_id: game,
  action: 1,
  amount,
  timestamp: at(day),
})
const quit = (game: number, day: string, amount: number): PlayerAction => ({
  game_id: game,
  action: 2,
  amount,
  timestamp: at(day, 23),
})

const history = [
  buyin(1, '2025-12-30'),
  quit(1, '2025-12-30', 3),
  buyin(2, '2026-02-01'),
  buyin(2, '2026-02-01'),
  quit(2, '2026-02-01', 0),
  { game_id: 3, action: 0, amount: null, timestamp: at('2026-03-01') },
]

describe('calculateStats', () => {
  it('sums buy-ins and quits over all time', () => {
    const s = calculateStats(history, { from: null, to: null })
    expect(s).toMatchObject({ gamesPlayed: 3, totalBuyin: 3, buyinCount: 3, profit: 0, roi: 0 })
    expect(s.avgBuyinsPerGame).toBe(1)
  })

  it('keeps only actions inside the period, both days inclusive', () => {
    const s = calculateStats(history, { from: '2026-01-01', to: '2026-02-01' })
    expect(s).toMatchObject({ gamesPlayed: 1, totalBuyin: 2, profit: -2, roi: -100 })
  })

  it('has zero ROI without buy-ins', () => {
    expect(calculateStats([], { from: null, to: null })).toMatchObject({
      roi: 0,
      avgBuyinsPerGame: 0,
    })
  })
})

describe('games past midnight', () => {
  // Вечер 10 ноября: закуп в 20:00, выход в 01:30 уже 11-го
  const night: PlayerAction[] = [
    { game_id: 7, action: 1, amount: 10, timestamp: at('2026-11-10', 20) },
    {
      game_id: 7,
      action: 2,
      amount: 25,
      timestamp: new Date('2026-11-11T01:30:00').getTime() / 1000,
    },
  ]

  it('keeps the whole game in the period of its evening', () => {
    const evening = { from: '2026-11-10', to: '2026-11-10' }
    expect(gamesInPeriod(night, evening)).toEqual(new Set([7]))
    expect(calculateStats(night, evening)).toMatchObject({ gamesPlayed: 1, profit: 15 })
    expect(cashRecords(night, evening).biggestWin?.net).toBe(15)
  })

  it('does not turn the win into a loss at the day boundary', () => {
    const before = { from: null, to: '2026-11-10' }
    const after = { from: '2026-11-11', to: null }
    expect(cashWinStreak(night, before)).toEqual({ current: 1, best: 1 })
    expect(calculateStats(night, after)).toMatchObject({ gamesPlayed: 0, profit: 0 })
  })
})

describe('roiHistory', () => {
  it('reports cumulative ROI at the end of each day', () => {
    expect(roiHistory(history)).toEqual([
      { date: '2025-12-30', roi: 200 },
      { date: '2026-02-01', roi: 0 },
    ])
  })
})

describe('earliestDay', () => {
  it('finds the first day across players', () => {
    expect(earliestDay([[buyin(2, '2026-02-01')], history])).toBe('2025-12-30')
    expect(earliestDay([[], []])).toBeNull()
  })
})

const result = (
  id: number,
  day: string,
  rank: number,
  total: number,
  duration: number | null = 3600,
): MyTournamentResult => ({
  tournament_id: id,
  start_time: `${day}T17:00:00`,
  end_time: new Date(`${day}T22:00:00`).toISOString(),
  rank,
  total_players: total,
  duration_seconds: duration,
})

describe('calculateTournamentStats', () => {
  const results = [
    result(3, '2026-03-10', 4, 5, null),
    result(2, '2026-02-10', 3, 3, 1800),
    result(1, '2026-01-10', 1, 4, 5400),
  ]

  it('counts wins, podiums, places and time over all time', () => {
    const s = calculateTournamentStats(results, { from: null, to: null })
    expect(s).toMatchObject({ played: 3, wins: 1, podiums: 2, bestPlace: 1 })
    expect(s.avgPlace).toBeCloseTo(8 / 3)
    expect(s.podiumRate).toBeCloseTo(200 / 3)
    // Победа — 100%, вылет первым — 0%, 4-й из 5 — 25%
    expect(s.avgOutlasted).toBeCloseTo((100 + 0 + 25) / 3)
    expect(s.avgDurationSeconds).toBe(3600)
  })

  it('keeps only tournaments finished inside the period', () => {
    const s = calculateTournamentStats(results, { from: '2026-02-01', to: '2026-02-28' })
    expect(s).toMatchObject({ played: 1, wins: 0, podiums: 1, bestPlace: 3, avgPlace: 3 })
  })

  it('is empty without tournaments', () => {
    expect(calculateTournamentStats([], { from: null, to: null })).toEqual({
      played: 0,
      wins: 0,
      podiums: 0,
      podiumRate: 0,
      avgPlace: 0,
      bestPlace: null,
      avgOutlasted: 0,
      avgDurationSeconds: null,
    })
  })

  it('treats a lone entrant as having outlasted everyone', () => {
    expect(
      calculateTournamentStats([result(9, '2026-04-01', 1, 1)], { from: null, to: null }),
    ).toMatchObject({ avgOutlasted: 100 })
  })
})

describe('cashWinStreak', () => {
  const all = { from: null, to: null }
  const game = (id: number, day: string, net: number): PlayerAction[] => [
    buyin(id, day, 10),
    quit(id, day, 10 + net),
  ]
  const history = [
    ...game(1, '2026-01-01', 5),
    ...game(2, '2026-01-08', 2),
    ...game(3, '2026-01-15', 0),
    ...game(4, '2026-01-22', 1),
    ...game(5, '2026-01-29', 3),
    ...game(6, '2026-02-05', 4),
  ]

  it('counts the running streak and the best one; break-even breaks it', () => {
    expect(cashWinStreak(history, all)).toEqual({ current: 3, best: 3 })
  })

  it('orders games by time, not by id', () => {
    const shuffled = [...game(9, '2026-01-01', -1), ...game(2, '2026-02-01', 1)]
    expect(cashWinStreak(shuffled, all)).toEqual({ current: 1, best: 1 })
  })

  it('resets the current streak after a loss', () => {
    expect(cashWinStreak([...history, ...game(7, '2026-02-12', -2)], all)).toEqual({
      current: 0,
      best: 3,
    })
  })

  it('ignores the game still in progress', () => {
    const live = [...history, buyin(7, '2026-02-12', 10)]
    expect(cashWinStreak(live, all, 7)).toEqual({ current: 3, best: 3 })
    expect(cashWinStreak(live, all)).toEqual({ current: 0, best: 3 })
  })

  it('counts only games inside the period', () => {
    expect(cashWinStreak(history, { from: '2026-01-01', to: '2026-01-10' })).toEqual({
      current: 2,
      best: 2,
    })
  })

  it('does not treat float dust as a win', () => {
    const dust = [
      buyin(1, '2026-01-01', 0.1),
      buyin(1, '2026-01-01', 0.2),
      quit(1, '2026-01-01', 0.3),
    ]
    expect(cashWinStreak(dust, all)).toEqual({ current: 0, best: 0 })
  })
})

describe('tournamentWinStreak', () => {
  const all = { from: null, to: null }

  it('counts first places in a row by end time', () => {
    const results = [
      result(4, '2026-04-01', 1, 5),
      result(1, '2026-01-01', 1, 4),
      result(3, '2026-03-01', 1, 4),
      result(2, '2026-02-01', 2, 4),
    ]
    expect(tournamentWinStreak(results, all)).toEqual({ current: 2, best: 2 })
  })

  it('is zero without wins', () => {
    expect(tournamentWinStreak([result(1, '2026-01-01', 2, 4)], all)).toEqual({
      current: 0,
      best: 0,
    })
  })
})

describe('cashRecords', () => {
  const all = { from: null, to: null }
  const game = (id: number, day: string, net: number): PlayerAction[] => [
    buyin(id, day, 10),
    quit(id, day, 10 + net),
  ]
  const history = [
    ...game(1, '2026-01-01', 5),
    ...game(2, '2026-01-08', -7),
    ...game(3, '2026-01-15', 12),
    ...game(4, '2026-01-22', -3),
    ...game(5, '2026-01-29', 12),
  ]

  it('finds the biggest win and loss of a single game; ties keep the earlier game', () => {
    const r = cashRecords(history, all)
    expect(r.biggestWin).toMatchObject({ gameId: 3, net: 12 })
    expect(r.biggestLoss).toMatchObject({ gameId: 2, net: -7 })
  })

  it('counts only games inside the period and skips the live one', () => {
    const r = cashRecords(
      [...history, buyin(6, '2026-02-01', 50)],
      { from: '2026-01-20', to: null },
      6,
    )
    expect(r.biggestWin).toMatchObject({ gameId: 5, net: 12 })
    expect(r.biggestLoss).toMatchObject({ gameId: 4, net: -3 })
  })

  it('has no record without wins or losses; break-even is neither', () => {
    expect(cashRecords(game(1, '2026-01-01', 0), all)).toEqual({
      biggestWin: null,
      biggestLoss: null,
    })
    expect(cashRecords([], all)).toEqual({ biggestWin: null, biggestLoss: null })
  })
})
