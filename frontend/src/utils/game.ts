import type { GamePlayer, GameRules } from '@/types/api'
import { t } from '@/i18n'
import { formatChips } from './format'

/** Подсказка до отправки (сервер проверяет то же самое и остаётся источником правды). */
export function quitProblem(chips: unknown, rules: GameRules, bankChips: number): string | null {
  if (typeof chips !== 'number' || !Number.isInteger(chips) || chips < 0) {
    return t('game.problems.notInteger')
  }
  if (chips % rules.quit_step !== 0) {
    return t('game.problems.notMultiple', { step: formatChips(rules.quit_step) })
  }
  if (chips > rules.max_quit_chips) {
    return t('game.problems.overMax', { max: formatChips(rules.max_quit_chips) })
  }
  if (chips > bankChips) return t('game.problems.overBank', { bank: formatChips(bankChips) })
  return null
}

export function chipsToMoney(chips: number, rules: GameRules): number {
  return (chips / rules.chip_count) * rules.chip_value
}

/**
 * Сколько фишек добрать от Ludoman, чтобы выход прошёл: недостача до банка,
 * округлённая вверх до шага выхода (добор тоже кратен шагу). 0 — добирать не нужно.
 */
export function ludomanShortfall(chips: number, rules: GameRules, bankChips: number): number {
  if (
    !Number.isInteger(chips) ||
    chips <= bankChips ||
    chips > rules.max_quit_chips ||
    chips % rules.quit_step !== 0
  ) {
    return 0
  }
  return Math.ceil((chips - bankChips) / rules.quit_step) * rules.quit_step
}

/** За столом — сверху, дальше по объёму закупов, потом по имени. */
export function sortPlayers(players: GamePlayer[]): GamePlayer[] {
  return [...players].sort(
    (a, b) =>
      Number(b.in_game) - Number(a.in_game) ||
      b.buyin_amount - a.buyin_amount ||
      a.name.localeCompare(b.name, 'ru'),
  )
}
