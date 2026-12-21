import { ACTION_BUYIN, ACTION_QUIT, type MyTournamentResult, type PlayerAction } from '@/types/api'
import { isoDay, parseServerDate, roundMoney } from './format'

export interface PlayerStats {
  gamesPlayed: number
  totalBuyin: number
  buyinCount: number
  avgBuyinsPerGame: number
  profit: number
  /** Прибыль / закупы, в процентах; без закупов — 0. */
  roi: number
}

export interface Period {
  /** YYYY-MM-DD включительно; null — без границы. */
  from: string | null
  to: string | null
}

function dayStart(day: string): number {
  return new Date(`${day}T00:00:00`).getTime()
}

function dayEnd(day: string): number {
  return new Date(`${day}T23:59:59.999`).getTime()
}

function inPeriodAt(ms: number, period: Period): boolean {
  if (period.from && ms < dayStart(period.from)) return false
  if (period.to && ms > dayEnd(period.to)) return false
  return true
}

export function inPeriod(action: PlayerAction, period: Period): boolean {
  return inPeriodAt(action.timestamp * 1000, period)
}

/** Ночная запись (до 06:00) относится к вечеру накануне — как в статистике клуба. */
const EVENING_CUTOFF_MS = 6 * 60 * 60 * 1000

/**
 * Игры, чей вечер (по первой записи игры) попадает в период. Период берёт или отбрасывает
 * игру целиком: граница суток не должна отрезать выходы от закупов той же игры.
 */
export function gamesInPeriod(actions: PlayerAction[], period: Period): Set<number> {
  const first = new Map<number, number>()
  for (const a of actions) {
    const seen = first.get(a.game_id)
    if (seen === undefined || a.timestamp < seen) first.set(a.game_id, a.timestamp)
  }
  const games = new Set<number>()
  for (const [gameId, timestamp] of first) {
    const evening = isoDay(new Date(timestamp * 1000 - EVENING_CUTOFF_MS))
    if ((!period.from || evening >= period.from) && (!period.to || evening <= period.to)) {
      games.add(gameId)
    }
  }
  return games
}

/** Записи игр периода, см. `gamesInPeriod`. */
export function actionsInPeriod(actions: PlayerAction[], period: Period): PlayerAction[] {
  const games = gamesInPeriod(actions, period)
  return actions.filter((a) => games.has(a.game_id))
}

export function tournamentInPeriod(result: MyTournamentResult, period: Period): boolean {
  return inPeriodAt(parseServerDate(result.end_time).getTime(), period)
}

/** Игры считаются по любым действиям игрока в играх периода, деньги — только по закупам и выходам. */
export function calculateStats(actions: PlayerAction[], period: Period): PlayerStats {
  const games = new Set<number>()
  let totalBuyin = 0
  let totalQuit = 0
  let buyinCount = 0
  for (const action of actionsInPeriod(actions, period)) {
    games.add(action.game_id)
    if (action.action === ACTION_BUYIN) {
      totalBuyin += action.amount ?? 0
      buyinCount += 1
    } else if (action.action === ACTION_QUIT) {
      totalQuit += action.amount ?? 0
    }
  }
  const profit = totalQuit - totalBuyin
  return {
    gamesPlayed: games.size,
    totalBuyin,
    buyinCount,
    avgBuyinsPerGame: games.size > 0 ? buyinCount / games.size : 0,
    profit,
    roi: totalBuyin > 0 ? (profit / totalBuyin) * 100 : 0,
  }
}

export interface RoiPoint {
  /** YYYY-MM-DD, локальная дата. */
  date: string
  roi: number
}

/** Накопительный ROI на конец каждого дня с действиями. */
export function roiHistory(actions: PlayerAction[]): RoiPoint[] {
  const sorted = [...actions].sort((a, b) => a.timestamp - b.timestamp)
  const byDay = new Map<string, number>()
  let buyin = 0
  let quit = 0
  for (const action of sorted) {
    if (action.action === ACTION_BUYIN) buyin += action.amount ?? 0
    else if (action.action === ACTION_QUIT) quit += action.amount ?? 0
    else continue
    const roi = buyin > 0 ? ((quit - buyin) / buyin) * 100 : 0
    byDay.set(isoDay(new Date(action.timestamp * 1000)), Math.round(roi * 10) / 10)
  }
  return [...byDay].map(([date, roi]) => ({ date, roi }))
}

/** Самый ранний день с действиями — граница «за всё время». */
export function earliestDay(actionLists: PlayerAction[][]): string | null {
  let min = Infinity
  for (const list of actionLists) for (const a of list) min = Math.min(min, a.timestamp)
  return Number.isFinite(min) ? isoDay(new Date(min * 1000)) : null
}

/** Призовые места — тройка, как у медалей в боте. */
export const PODIUM_RANK = 3

export interface TournamentStats {
  played: number
  wins: number
  podiums: number
  /** Доля призовых мест, в процентах. */
  podiumRate: number
  avgPlace: number
  bestPlace: number | null
  /** Средняя доля обойдённых соперников: 100% — победа, 0% — вылет первым. */
  avgOutlasted: number
  avgDurationSeconds: number | null
}

export function calculateTournamentStats(
  results: MyTournamentResult[],
  period: Period,
): TournamentStats {
  let played = 0
  let wins = 0
  let podiums = 0
  let placeSum = 0
  let outlastedSum = 0
  let bestPlace: number | null = null
  let durationSum = 0
  let durationCount = 0
  for (const r of results) {
    if (!tournamentInPeriod(r, period)) continue
    played += 1
    if (r.rank === 1) wins += 1
    if (r.rank <= PODIUM_RANK) podiums += 1
    placeSum += r.rank
    bestPlace = bestPlace === null ? r.rank : Math.min(bestPlace, r.rank)
    outlastedSum += r.total_players > 1 ? (r.total_players - r.rank) / (r.total_players - 1) : 1
    if (r.duration_seconds !== null) {
      durationSum += r.duration_seconds
      durationCount += 1
    }
  }
  return {
    played,
    wins,
    podiums,
    podiumRate: played > 0 ? (podiums / played) * 100 : 0,
    avgPlace: played > 0 ? placeSum / played : 0,
    bestPlace,
    avgOutlasted: played > 0 ? (outlastedSum / played) * 100 : 0,
    avgDurationSeconds: durationCount > 0 ? durationSum / durationCount : null,
  }
}

export interface WinStreak {
  /** Победы подряд до последней игры включительно; 0 — последняя не выиграна. */
  current: number
  best: number
}

function streakOf(wins: boolean[]): WinStreak {
  let current = 0
  let best = 0
  for (const won of wins) {
    current = won ? current + 1 : 0
    best = Math.max(best, current)
  }
  return { current, best }
}

export interface CashGameResult {
  gameId: number
  /** Unix-время первой моей записи в игре, в секундах. */
  start: number
  /** Выходы − закупы, округлено до цента. */
  net: number
}

/**
 * Мои итоги по кэш-играм периода, по времени. Игры без закупа не считаются;
 * идущая игра ещё без итога — её тоже не считаем.
 */
export function cashGameResults(
  actions: PlayerAction[],
  period: Period,
  activeGameId: number | null = null,
): CashGameResult[] {
  const games = new Map<number, { start: number; buyin: number; quit: number; buyins: number }>()
  for (const a of actionsInPeriod(actions, period)) {
    if (a.game_id === activeGameId) continue
    const g = games.get(a.game_id) ?? { start: a.timestamp, buyin: 0, quit: 0, buyins: 0 }
    g.start = Math.min(g.start, a.timestamp)
    if (a.action === ACTION_BUYIN) {
      g.buyin += a.amount ?? 0
      g.buyins += 1
    } else if (a.action === ACTION_QUIT) g.quit += a.amount ?? 0
    games.set(a.game_id, g)
  }
  return (
    [...games.entries()]
      .filter(([, g]) => g.buyins > 0)
      // Округление до цента: 0.1 + 0.2 − 0.3 не должно считаться выигрышем
      .map(([gameId, g]) => ({ gameId, start: g.start, net: roundMoney(g.quit - g.buyin) }))
      .sort((a, b) => a.start - b.start)
  )
}

/** Серия кэш-игр в плюсе (выходы − закупы > 0); ноль и минус её обрывают. */
export function cashWinStreak(
  actions: PlayerAction[],
  period: Period,
  activeGameId: number | null = null,
): WinStreak {
  return streakOf(cashGameResults(actions, period, activeGameId).map((g) => g.net > 0))
}

export interface CashRecords {
  /** Самая большая победа за игру; null — в плюс не выходил. */
  biggestWin: CashGameResult | null
  /** Самый большой проигрыш за игру (net < 0); null — в минус не уходил. */
  biggestLoss: CashGameResult | null
}

/** При равенстве — более ранняя игра: рекорд поставлен тогда. */
export function cashRecords(
  actions: PlayerAction[],
  period: Period,
  activeGameId: number | null = null,
): CashRecords {
  let biggestWin: CashGameResult | null = null
  let biggestLoss: CashGameResult | null = null
  for (const g of cashGameResults(actions, period, activeGameId)) {
    if (g.net > 0 && (!biggestWin || g.net > biggestWin.net)) biggestWin = g
    if (g.net < 0 && (!biggestLoss || g.net < biggestLoss.net)) biggestLoss = g
  }
  return { biggestWin, biggestLoss }
}

/** Серия турнирных побед (1-е место) подряд. */
export function tournamentWinStreak(results: MyTournamentResult[], period: Period): WinStreak {
  const ordered = results
    .filter((r) => tournamentInPeriod(r, period))
    .sort((a, b) => parseServerDate(a.end_time).getTime() - parseServerDate(b.end_time).getTime())
  return streakOf(ordered.map((r) => r.rank === 1))
}
