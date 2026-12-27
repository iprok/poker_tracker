import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/services/http'
import { errorMessage, errorText } from '@/utils/errorMessages'
import { formatMoney } from '@/utils/format'
import { detectLocale, i18n, setLocale, t } from '..'

afterEach(() => {
  setLocale('ru', false)
  localStorage.clear()
  vi.unstubAllGlobals()
})

describe('detectLocale', () => {
  it('prefers the saved choice', () => {
    localStorage.setItem('locale', 'bg')
    expect(detectLocale()).toBe('bg')
  })

  it('ignores a saved value it does not support', () => {
    localStorage.setItem('locale', 'de')
    vi.stubGlobal('navigator', { languages: ['de-DE'] })
    expect(detectLocale()).toBe('ru')
  })

  it('takes the first supported browser language', () => {
    vi.stubGlobal('navigator', { languages: ['de-DE', 'en-US', 'bg'] })
    expect(detectLocale()).toBe('en')
  })
})

describe('setLocale', () => {
  it('switches messages, remembers the choice and sets <html lang>', () => {
    setLocale('en')
    expect(t('common.cancel')).toBe('Cancel')
    expect(localStorage.getItem('locale')).toBe('en')
    expect(document.documentElement.lang).toBe('en')
  })
})

describe('plurals', () => {
  it.each([
    ['ru', 1, '1 д'],
    ['en', 2, '2 d'],
  ] as const)('%s %s', (locale, n, expected) => {
    setLocale(locale, false)
    expect(t('common.daysShort', { n })).toBe(expected)
  })

  it('uses three Russian forms', () => {
    i18n.global.mergeLocaleMessage('ru', { probe: '{n} игра | {n} игры | {n} игр' } as never)
    const probe = (n: number) => i18n.global.t('probe' as never, n)
    expect([1, 2, 5, 11, 21, 22, 25].map(probe)).toEqual([
      '1 игра',
      '2 игры',
      '5 игр',
      '11 игр',
      '21 игра',
      '22 игры',
      '25 игр',
    ])
  })
})

describe('error messages', () => {
  it('maps dotted backend codes and unknown codes', () => {
    setLocale('en', false)
    expect(errorMessage('auth.unauthenticated')).toBe('Sign in to continue')
    expect(errorMessage('no_such_code')).toBe('Something went wrong')
    expect(errorMessage('fallback')).toBe('Something went wrong')
  })

  it('shows the server text of a tournament rule only in Russian', () => {
    const error = new ApiError(409, 'tournament_rule', 'Турнир уже начат.')
    expect(errorText(error)).toBe('Турнир уже начат.')
    setLocale('bg', false)
    expect(errorText(error)).toBe('Действието не е достъпно на текущия етап от турнира')
  })
})

describe('number formatting', () => {
  it('follows the language', () => {
    expect(formatMoney(1234.5, 'EUR').replace(/\s/g, ' ')).toBe('1 234,50 EUR')
    setLocale('en', false)
    expect(formatMoney(1234.5, 'EUR')).toBe('1,234.50 EUR')
  })
})
