import type { ClubPlayer } from '@/types/club'
import { LOCALE_TAGS, currentLocale, t } from '@/i18n'
import { formatMoney, formatPercent, formatSignedMoney } from './format'

const signedNumbers = new Map<string, Intl.NumberFormat>()

/** Подпись полосы без валюты: в узкой колонке «+139,00 EUR» переносится. */
export function formatSignedNumber(value: number): string {
  const tag = LOCALE_TAGS[currentLocale()]
  let f = signedNumbers.get(tag)
  if (!f) {
    f = new Intl.NumberFormat(tag, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
      signDisplay: 'exceptZero',
    })
    signedNumbers.set(tag, f)
  }
  return f.format(value).replace('-', '−')
}

export type TopKey = 'profit' | 'loss' | 'roi' | 'buyins' | 'quits' | 'operations'

export interface TopRow {
  player: ClubPlayer
  value: number
  label: string
  hint?: string
}

export interface TopList {
  key: TopKey
  title: string
  /** Подпись вкладки на мобильном. */
  short: string
  tone: 'primary' | 'destructive' | 'gold'
  rows: TopRow[]
}

const TOP = 10

/** Шесть топов из рейтинга; убыток и прибыль не пересекаются, ROI — среди тех же отфильтрованных. */
export function buildTops(players: ClubPlayer[], currency: string): TopList[] {
  const pick = (
    list: ClubPlayer[],
    value: (p: ClubPlayer) => number,
    label: (p: ClubPlayer) => string,
    hint?: (p: ClubPlayer) => string,
  ): TopRow[] =>
    [...list]
      .sort(
        (a, b) => value(b) - value(a) || a.name.localeCompare(b.name, LOCALE_TAGS[currentLocale()]),
      )
      .slice(0, TOP)
      .map((player) => ({
        player,
        value: value(player),
        label: label(player),
        hint: hint?.(player),
      }))

  return [
    {
      key: 'profit',
      title: t('club.tops.profit.title'),
      short: t('club.tops.profit.short'),
      tone: 'primary',
      rows: pick(
        players.filter((p) => p.pl > 0),
        (p) => p.pl,
        (p) => formatSignedMoney(p.pl, currency),
      ),
    },
    {
      key: 'loss',
      title: t('club.tops.loss.title'),
      short: t('club.tops.loss.short'),
      tone: 'destructive',
      rows: pick(
        players.filter((p) => p.pl < 0),
        (p) => -p.pl,
        (p) => formatSignedMoney(p.pl, currency),
      ),
    },
    {
      key: 'roi',
      title: t('club.tops.roi.title'),
      short: t('club.tops.roi.short'),
      tone: 'gold',
      rows: pick(
        players.filter((p) => p.roi > 0),
        (p) => p.roi,
        (p) => formatPercent(p.roi),
      ),
    },
    {
      key: 'buyins',
      title: t('club.tops.buyins.title'),
      short: t('club.tops.buyins.short'),
      tone: 'gold',
      rows: pick(
        players,
        (p) => p.buyin_sum,
        (p) => formatMoney(p.buyin_sum, currency),
      ),
    },
    {
      key: 'quits',
      title: t('club.tops.quits.title'),
      short: t('club.tops.quits.short'),
      tone: 'gold',
      rows: pick(
        players,
        (p) => p.quit_sum,
        (p) => formatMoney(p.quit_sum, currency),
      ),
    },
    {
      key: 'operations',
      title: t('club.tops.operations.title'),
      short: t('club.tops.operations.short'),
      tone: 'gold',
      rows: pick(
        players,
        (p) => p.buyin_count + p.quit_count,
        (p) => String(p.buyin_count + p.quit_count),
        (p) => `${p.buyin_count}+${p.quit_count}`,
      ),
    },
  ]
}

/** Доля от максимума для полосы, в процентах; 0 — без полосы. */
export function barShare(value: number, max: number): number {
  return max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0
}

const MONTHS = [
  'jan',
  'feb',
  'mar',
  'apr',
  'may',
  'jun',
  'jul',
  'aug',
  'sep',
  'oct',
  'nov',
  'dec',
] as const

/** «2026-03» → «мар»; у января и у первого месяца ряда — ещё и год. */
export function monthLabel(month: string, index: number): { short: string; year: string | null } {
  const [year, m] = month.split('-')
  const n = Number(m) - 1
  const key = MONTHS[n]
  return {
    short: key ? t(`club.months.${key}`) : month,
    year: n === 0 || index === 0 ? year : null,
  }
}

const WEEKDAY_KEYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'] as const

/** Короткие дни недели с понедельника, на текущем языке. */
export function weekdayLabels(): string[] {
  return WEEKDAY_KEYS.map((key) => t(`club.weekdays.${key}`))
}

export interface Column {
  key: string
  value: number
  label: string
  /** Вторая строка подписи (год под месяцем). */
  sub?: string | null
  /** Текст выбранного столбца: «окт 2026 — 612,00 EUR, 22 вечера». */
  detail: string
}
