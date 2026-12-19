import { describe, expect, it } from 'vitest'
import type { GamePlayer, GameRules } from '@/types/api'
import { chipsToMoney, ludomanShortfall, quitProblem, sortPlayers } from '../game'

const rules: GameRules = {
  chip_count: 3000,
  chip_value: 1,
  currency: 'EUR',
  quit_step: 1500,
  max_buyins: 10,
  max_quit_chips: 60000,
}

describe('quitProblem', () => {
  it.each([
    [0, null],
    [4500, null],
    [1000, 'Количество должно быть кратно 1 500'],
    [6000, 'В банке только 4 500 фишек'],
    [-1500, 'Введите целое число фишек'],
    [NaN, 'Введите целое число фишек'],
    ['', 'Введите целое число фишек'],
  ])('%s -> %s', (chips, expected) => {
    expect(quitProblem(chips, rules, 4500)?.replace(/\s/g, ' ') ?? null).toBe(
      expected?.replace(/\s/g, ' ') ?? null,
    )
  })
})

describe('quit cap', () => {
  it('rejects more than the cap even when the bank holds more', () => {
    expect(quitProblem(61500, rules, 100_000)?.replace(/\s/g, ' ')).toBe(
      'За один выход — не больше 60 000 фишек',
    )
    expect(quitProblem(60000, rules, 100_000)).toBeNull()
  })

  it('offers no Ludoman top-up past the cap', () => {
    expect(ludomanShortfall(61500, rules, 3000)).toBe(0)
    expect(ludomanShortfall(60000, rules, 57000)).toBe(3000)
  })
})

describe('money', () => {
  it('converts chips to money', () => {
    expect(chipsToMoney(4500, rules)).toBe(1.5)
  })
})

describe('sortPlayers', () => {
  const player = (name: string, inGame: boolean, buyin: number): GamePlayer => ({
    user_id: name.length,
    name,
    buyin_count: 1,
    buyin_chips: 3000,
    buyin_amount: buyin,
    quit_count: 0,
    quit_chips: 0,
    quit_amount: 0,
    balance: -buyin,
    in_game: inGame,
  })

  it('puts players at the table first, then bigger buy-ins', () => {
    const sorted = sortPlayers([
      player('Аня', false, 5),
      player('Боря', true, 1),
      player('Вова', true, 3),
    ])
    expect(sorted.map((p) => p.name)).toEqual(['Вова', 'Боря', 'Аня'])
  })
})

describe('ludomanShortfall', () => {
  it('covers exactly the missing chips in quit steps', () => {
    expect(ludomanShortfall(6000, rules, 4500)).toBe(1500)
    expect(ludomanShortfall(9000, rules, 4500)).toBe(4500)
    expect(ludomanShortfall(4500, rules, 4500)).toBe(0)
    expect(ludomanShortfall(1000, rules, 0)).toBe(0)
  })
})
