import { ChartLine, ChartNoAxesColumn, Spade, Trophy } from 'lucide-vue-next'
import type { RouteLocationNormalizedLoaded } from 'vue-router'

export const NAV_ITEMS = [
  { to: '/', label: 'nav.game', icon: Spade },
  { to: '/stats', label: 'nav.stats', icon: ChartLine },
  { to: '/club', label: 'nav.club', icon: ChartNoAxesColumn },
  { to: '/tournaments', label: 'nav.tournaments', icon: Trophy },
] as const

export type NavItem = (typeof NAV_ITEMS)[number]

/** Вкладка активна и на вложенных экранах (турнир): их meta.parent указывает на вкладку. */
export function isNavActive(item: NavItem, route: RouteLocationNormalizedLoaded): boolean {
  if (item.to === '/') return route.path === '/'
  return (
    route.path === item.to || route.path.startsWith(`${item.to}/`) || route.meta.parent === item.to
  )
}
