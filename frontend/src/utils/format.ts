import { LOCALE_TAGS, currentLocale, t } from '@/i18n'

type FormatterKind = 'money' | 'integer' | 'average' | 'date' | 'dateTime' | 'started'

const OPTIONS: Record<FormatterKind, Intl.NumberFormatOptions | Intl.DateTimeFormatOptions> = {
  money: { minimumFractionDigits: 2, maximumFractionDigits: 2 },
  integer: { maximumFractionDigits: 0 },
  average: { maximumFractionDigits: 1 },
  date: { day: '2-digit', month: '2-digit', year: 'numeric' },
  dateTime: {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  },
  started: { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' },
}

// Форматтеры дорогие в создании: по одному на язык и вид
const cache = new Map<string, Intl.NumberFormat | Intl.DateTimeFormat>()

function formatter(kind: 'money' | 'integer' | 'average'): Intl.NumberFormat
function formatter(kind: 'date' | 'dateTime' | 'started'): Intl.DateTimeFormat
function formatter(kind: FormatterKind): Intl.NumberFormat | Intl.DateTimeFormat {
  // Чтение текущего языка делает computed/шаблон зависимым от него
  const tag = LOCALE_TAGS[currentLocale()]
  const key = `${tag}:${kind}`
  let f = cache.get(key)
  if (!f) {
    f =
      kind === 'money' || kind === 'integer' || kind === 'average'
        ? new Intl.NumberFormat(tag, OPTIONS[kind] as Intl.NumberFormatOptions)
        : new Intl.DateTimeFormat(tag, OPTIONS[kind] as Intl.DateTimeFormatOptions)
    cache.set(key, f)
  }
  return f
}

/** Часть дат backend отдаёт без зоны (naive UTC из SQLite): считаем их UTC. */
export function parseServerDate(value: string): Date {
  return new Date(/(Z|[+-]\d{2}:?\d{2})$/.test(value) ? value : `${value}Z`)
}

export const formatDate = (value: string): string =>
  formatter('date').format(parseServerDate(value))

export const formatDateTime = (value: string | null | undefined): string =>
  value ? formatter('dateTime').format(parseServerDate(value)) : t('common.noValue')

export const formatStarted = (value: string): string =>
  formatter('started').format(parseServerDate(value))

/** Фишки с разделителем тысяч: 15 000. */
export const formatChips = (chips: number): string => formatter('integer').format(chips)

/** Округление до цента: 0.1 + 0.2 не должно давать «−0,00». */
export function roundMoney(value: number): number {
  const rounded = Math.round(value * 100) / 100
  return Object.is(rounded, -0) ? 0 : rounded
}

export function formatMoney(value: number, currency: string): string {
  return `${formatter('money').format(roundMoney(value))} ${currency}`
}

/** Итог со знаком: «+1,50 EUR», «−2,00 EUR», «0,00 EUR». */
export function formatSignedMoney(value: number, currency: string): string {
  const rounded = roundMoney(value)
  const sign = rounded > 0 ? '+' : rounded < 0 ? '−' : ''
  return `${sign}${formatMoney(Math.abs(rounded), currency)}`
}

export function formatPercent(value: number): string {
  const rounded = Math.round(value * 10) / 10
  return `${formatter('average').format(Object.is(rounded, -0) ? 0 : rounded)}%`
}

export const formatAverage = (value: number): string => formatter('average').format(value)

/** Тон значения: плюс — primary, минус — destructive. */
export function toneOf(value: number): 'primary' | 'destructive' | 'default' {
  const rounded = roundMoney(value)
  return rounded > 0 ? 'primary' : rounded < 0 ? 'destructive' : 'default'
}

/** Длительность: `ч:мм:сс`; больше суток — `N д ч:мм:сс`. */
export function formatDuration(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds))
  const days = Math.floor(s / 86400)
  const h = Math.floor((s % 86400) / 3600)
  const m = String(Math.floor((s % 3600) / 60)).padStart(2, '0')
  const ss = String(s % 60).padStart(2, '0')
  const time = `${String(h).padStart(2, '0')}:${m}:${ss}`
  return days > 0 ? `${t('common.daysShort', { n: days })} ${time}` : time
}

/** YYYY-MM-DD в локальной зоне — значение для <input type="date">. */
export function isoDay(date: Date): string {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}
