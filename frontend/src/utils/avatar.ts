// DESIGN.md §1: единственное место с hex вне токенов — палитра аватаров игроков
export const AVATAR_COLORS = [
  '#10b981',
  '#f59e0b',
  '#60a5fa',
  '#f472b6',
  '#a78bfa',
  '#34d399',
  '#fb923c',
  '#22d3ee',
] as const

/** Тёмная буква на любом цвете палитры. */
export const AVATAR_INK = '#0b1512'

/** Цвет детерминирован по id игрока: у одного игрока он одинаков на всех экранах. */
export function avatarColor(id: string): string {
  let hash = 0
  for (const ch of id) hash = (hash * 31 + (ch.codePointAt(0) ?? 0)) >>> 0
  return AVATAR_COLORS[hash % AVATAR_COLORS.length]
}
