import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import { statsService } from '@/services/statsService'
import type { PlayerAction } from '@/types/api'
import { isoDay } from '@/utils/format'
import { calculateStats, earliestDay, type Period, type PlayerStats } from '@/utils/stats'
import { registerResettable } from './registry'

export interface PlayerHistory {
  userId: number
  name: string
  actions: PlayerAction[]
}

export interface PlayerRow extends PlayerHistory {
  stats: PlayerStats
}

export type PeriodPreset = 'year' | 'all' | 'custom'
export type StatsView = 'players' | 'me'
export type SortField =
  'roi' | 'profit' | 'gamesPlayed' | 'totalBuyin' | 'avgBuyinsPerGame' | 'name'

/** Меньше трёх игр — ROI ещё ни о чём не говорит. */
export const MIN_GAMES = 3

function startOfYear(): string {
  return isoDay(new Date(new Date().getFullYear(), 0, 1))
}

export const useStatsStore = defineStore('stats', () => {
  const players = shallowRef<PlayerHistory[]>([])
  const isLoading = ref(false)
  const error = shallowRef<Error | null>(null)
  const loaded = ref(false)

  const view = ref<StatsView>('players')
  const preset = ref<PeriodPreset>('year')
  const customFrom = ref(startOfYear())
  const customTo = ref(isoDay(new Date()))
  const search = ref('')
  const hideSmallSample = ref(true)
  const sortField = ref<SortField>('roi')
  const sortAsc = ref(false)

  const period = computed<Period>(() => {
    if (preset.value === 'all') return { from: null, to: null }
    if (preset.value === 'year') return { from: startOfYear(), to: null }
    return { from: customFrom.value || null, to: customTo.value || null }
  })

  const firstDay = computed(() => earliestDay(players.value.map((p) => p.actions)))

  const rows = computed<PlayerRow[]>(() => {
    const query = search.value.trim().toLowerCase()
    const list = players.value
      .map((p) => ({ ...p, stats: calculateStats(p.actions, period.value) }))
      .filter((p) => p.stats.gamesPlayed > 0)
      .filter((p) => !hideSmallSample.value || p.stats.gamesPlayed >= MIN_GAMES)
      .filter(
        (p) => !query || p.name.toLowerCase().includes(query) || String(p.userId).includes(query),
      )
    const dir = sortAsc.value ? 1 : -1
    return list.sort((a, b) => {
      if (sortField.value === 'name') return dir * a.name.localeCompare(b.name, 'ru')
      return (
        dir * (a.stats[sortField.value] - b.stats[sortField.value]) ||
        a.name.localeCompare(b.name, 'ru')
      )
    })
  })

  function setSort(field: SortField): void {
    if (sortField.value === field) sortAsc.value = !sortAsc.value
    else {
      sortField.value = field
      sortAsc.value = field === 'name'
    }
  }

  async function load(force = false): Promise<void> {
    if (isLoading.value || (loaded.value && !force)) return
    isLoading.value = true
    error.value = null
    try {
      const users = await statsService.users()
      players.value = await Promise.all(
        users.map(async (u) => ({
          userId: u.user_id,
          name: u.username || String(u.user_id),
          actions: await statsService.actions(u.user_id),
        })),
      )
      loaded.value = true
    } catch (e) {
      error.value = e instanceof Error ? e : new Error(String(e))
    } finally {
      isLoading.value = false
    }
  }

  function reset(): void {
    players.value = []
    loaded.value = false
    error.value = null
  }
  registerResettable(reset)

  return {
    players,
    rows,
    period,
    firstDay,
    view,
    preset,
    customFrom,
    customTo,
    search,
    hideSmallSample,
    sortField,
    sortAsc,
    isLoading,
    error,
    loaded,
    setSort,
    load,
    reset,
  }
})
