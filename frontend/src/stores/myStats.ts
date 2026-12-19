import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import { statsService } from '@/services/statsService'
import type { MyTournamentResult, PlayerAction } from '@/types/api'
import {
  calculateStats,
  calculateTournamentStats,
  cashRecords,
  cashWinStreak,
  inPeriod,
  tournamentInPeriod,
  tournamentWinStreak,
  type Period,
} from '@/utils/stats'
import { useGameStore } from './game'
import { registerResettable } from './registry'
import { useStatsStore } from './stats'

export const useMyStatsStore = defineStore('myStats', () => {
  const actions = shallowRef<PlayerAction[]>([])
  const tournaments = shallowRef<MyTournamentResult[]>([])
  const isLoading = ref(false)
  const error = shallowRef<Error | null>(null)
  const loaded = ref(false)

  const stats = useStatsStore()
  const gameStore = useGameStore()
  const period = computed<Period>(() => stats.period)

  const cash = computed(() => calculateStats(actions.value, period.value))
  const cashActions = computed(() => actions.value.filter((a) => inPeriod(a, period.value)))
  const tournament = computed(() => calculateTournamentStats(tournaments.value, period.value))
  const cashStreak = computed(() =>
    cashWinStreak(actions.value, period.value, gameStore.game?.id ?? null),
  )
  const records = computed(() =>
    cashRecords(actions.value, period.value, gameStore.game?.id ?? null),
  )
  const tournamentStreak = computed(() => tournamentWinStreak(tournaments.value, period.value))
  const tournamentResults = computed(() =>
    tournaments.value.filter((r) => tournamentInPeriod(r, period.value)),
  )

  async function load(userId: number, force = false): Promise<void> {
    if (isLoading.value || (loaded.value && !force)) return
    isLoading.value = true
    error.value = null
    try {
      const [myActions, myTournaments] = await Promise.all([
        statsService.actions(userId),
        statsService.myTournaments(),
      ])
      actions.value = myActions
      tournaments.value = myTournaments
      loaded.value = true
    } catch (e) {
      error.value = e instanceof Error ? e : new Error(String(e))
    } finally {
      isLoading.value = false
    }
  }

  function reset(): void {
    actions.value = []
    tournaments.value = []
    loaded.value = false
    error.value = null
  }
  registerResettable(reset)

  return {
    cash,
    cashActions,
    cashStreak,
    records,
    tournamentStreak,
    tournament,
    tournamentResults,
    isLoading,
    error,
    loaded,
    load,
    reset,
  }
})
