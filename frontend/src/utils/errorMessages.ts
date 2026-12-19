import { currentLocale, i18n, t } from '@/i18n'

type ErrorKey = keyof typeof import('@/i18n/locales/ru/common').default.errors

/** Коды backend с точкой (`auth.unauthenticated`) — в словаре через `_`: точка в ключе i18n — вложенность. */
function errorKey(code: string): ErrorKey | null {
  const key = code.replaceAll('.', '_')
  return key !== 'fallback' && i18n.global.te(`common.errors.${key}`, 'ru')
    ? (key as ErrorKey)
    : null
}

export function errorMessage(code: string | null | undefined): string {
  const key = code ? errorKey(code) : null
  return t(key ? `common.errors.${key}` : 'common.errors.fallback')
}

/**
 * Коды, у которых текст правила пишет сам backend (правила турнира живут в use cases бота,
 * и только он знает, что именно нарушено). Backend пишет по-русски, поэтому на других
 * языках показываем общий текст по коду.
 */
const SERVER_TEXT_CODES = new Set(['tournament_rule'])

/** Текст для пользователя по ошибке: по коду; message сервера — только для SERVER_TEXT_CODES. */
export function errorText(error: unknown): string {
  const { code, message } = (error ?? {}) as { code?: unknown; message?: unknown }
  if (
    typeof code === 'string' &&
    SERVER_TEXT_CODES.has(code) &&
    currentLocale() === 'ru' &&
    typeof message === 'string' &&
    message
  ) {
    return message
  }
  return errorMessage(typeof code === 'string' ? code : null)
}
