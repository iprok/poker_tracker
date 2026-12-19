import { computed, ref, shallowRef, watch } from 'vue'
import { defineStore } from 'pinia'
import { clubService } from '@/services/clubService'
import type { ClubPlayer, ClubStats } from '@/types/club'
import { isoDay } from '@/utils/format'
import { registerResettable } from './registry'

export type ClubPeriod = 'all' | 'year' | 'custom'
export type MinGames = '1' | '5' | '10' | '15'

export const useClubStore = defineStore('club', () => {
  const stats = shallowRef<ClubStats | null>(null)
  const isLoading = ref(false)
  const error = shallowRef<Error | null>(null)

  const preset = ref<ClubPeriod>('all')
  const customFrom = ref(isoDay(new Date(new Date().getFullYear(), 0, 1)))
  const customTo = ref(isoDay(new Date()))
  /** Порог выборки: на паре игр ROI и P/L — случайность, а не результат. */
  const minGames = ref<MinGames>('10')
  let callId = 0

  const period = computed(() => {
    if (preset.value === 'all') return { from: null, to: null }
    if (preset.value === 'year') return { from: `${new Date().getFullYear()}-01-01`, to: null }
    return { from: customFrom.value || null, to: customTo.value || null }
  })

  const players = computed<ClubPlayer[]>(() =>
    (stats.value?.players ?? []).filter((p) => p.games >= Number(minGames.value)),
  )
  const currency = computed(() => stats.value?.currency ?? 'EUR')

  async function load(): Promise<void> {
    const id = ++callId
    isLoading.value = true
    error.value = null
    try {
      const data = await clubService.get(period.value)
      if (id === callId) stats.value = data
    } catch (e) {
      if (id === callId) error.value = e instanceof Error ? e : new Error(String(e))
    } finally {
      if (id === callId) isLoading.value = false
    }
  }

  watch(period, () => void load(), { deep: true })

  function reset(): void {
    callId++
    stats.value = null
    error.value = null
    isLoading.value = false
  }
  registerResettable(reset)

  return {
    stats,
    players,
    currency,
    isLoading,
    error,
    preset,
    customFrom,
    customTo,
    minGames,
    period,
    load,
    reset,
  }
})
