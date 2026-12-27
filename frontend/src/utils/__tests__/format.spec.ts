import { describe, expect, it } from 'vitest'
import {
  formatDuration,
  formatPercent,
  formatSignedMoney,
  parseServerDate,
  toneOf,
} from '../format'

const plain = (s: string): string => s.replace(/\s/g, ' ')

describe('format', () => {
  it('signs money and never shows minus zero', () => {
    expect(plain(formatSignedMoney(1.5, 'EUR'))).toBe('+1,50 EUR')
    expect(plain(formatSignedMoney(-2, 'EUR'))).toBe('−2,00 EUR')
    expect(plain(formatSignedMoney(0.1 + 0.2 - 0.3, 'EUR'))).toBe('0,00 EUR')
    expect(toneOf(-0.001)).toBe('default')
  })

  it('formats durations with days past 24 hours', () => {
    expect(formatDuration(3725)).toBe('01:02:05')
    expect(formatDuration(90061)).toBe('1 д 01:01:01')
    expect(formatDuration(-5)).toBe('00:00:00')
  })

  it('treats naive server dates as UTC', () => {
    expect(parseServerDate('2026-10-29T17:16:55').toISOString()).toBe('2026-10-29T17:16:55.000Z')
    expect(parseServerDate('2026-10-29T17:16:55+02:00').toISOString()).toBe(
      '2026-10-29T15:16:55.000Z',
    )
  })

  it('formats percent', () => {
    expect(formatPercent(-0.04)).toBe('0%')
    expect(formatPercent(12.345)).toBe('12,3%')
  })
})
