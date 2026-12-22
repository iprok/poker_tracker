import { createI18n } from 'vue-i18n'
import bg from './locales/bg'
import en from './locales/en'
import ru, { type MessageSchema } from './locales/ru'

export const LOCALES = ['ru', 'en', 'bg'] as const
export type Locale = (typeof LOCALES)[number]

/** Теги для Intl: числа, даты и `<html lang>`. */
export const LOCALE_TAGS: Record<Locale, string> = { ru: 'ru-RU', en: 'en-GB', bg: 'bg-BG' }

export const LOCALE_LABELS: Record<Locale, string> = { ru: 'RU', en: 'EN', bg: 'BG' }

export const DEFAULT_LOCALE: Locale = 'ru'
const STORAGE_KEY = 'locale'

/** Русский: 1 игра, 2 игры, 5 игр — три формы через «|». */
function slavicRule(choice: number, choicesLength: number): number {
  if (choicesLength < 3) return Math.abs(choice) === 1 ? 0 : 1
  const n = Math.abs(choice) % 100
  const last = n % 10
  if (n > 10 && n < 20) return 2
  if (last === 1) return 0
  if (last >= 2 && last <= 4) return 1
  return 2
}

/** Английский и болгарский: 1 — единственное число, остальное (и 0) — множественное. */
function oneOtherRule(choice: number): number {
  return Math.abs(choice) === 1 ? 0 : 1
}

export function isLocale(value: unknown): value is Locale {
  return typeof value === 'string' && (LOCALES as readonly string[]).includes(value)
}

/** Сохранённый выбор, иначе язык браузера, иначе русский. */
export function detectLocale(): Locale {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (isLocale(saved)) return saved
  } catch {
    // Приватный режим Safari: без localStorage просто не запоминаем выбор
  }
  const preferred = typeof navigator === 'undefined' ? [] : (navigator.languages ?? [])
  for (const tag of preferred) {
    const base = tag.toLowerCase().split('-')[0]
    if (isLocale(base)) return base
  }
  return DEFAULT_LOCALE
}

export const i18n = createI18n<[MessageSchema], Locale, false>({
  legacy: false,
  locale: DEFAULT_LOCALE,
  fallbackLocale: DEFAULT_LOCALE,
  messages: { ru, en, bg },
  pluralRules: { ru: slavicRule, en: oneOtherRule, bg: oneOtherRule },
})

export function currentLocale(): Locale {
  return i18n.global.locale.value
}

export function setLocale(locale: Locale, remember = true): void {
  i18n.global.locale.value = locale
  if (typeof document !== 'undefined') document.documentElement.lang = locale
  if (!remember) return
  try {
    localStorage.setItem(STORAGE_KEY, locale)
  } catch {
    // см. detectLocale
  }
}

/** Для кода вне компонентов (stores, utils): тот же t, что и в шаблонах. */
export const t = i18n.global.t
