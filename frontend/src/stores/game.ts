import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import { gameService } from '@/services/gameService'
import type { GameEnvelope } from '@/types/api'
import { registerResettable } from './registry'

export type GameAction = 'start' | 'buyin' | 'quit' | 'ludoman' | 'end'

/** С чем открыто подтверждение: см. `gameService`. */
export interface ActionTarget {
  /** null — игры не было (старт). */
  gameId: number | null
  operationId: string
}

/** Ответы, после которых подтверждение устарело: экран надо обновить и спросить заново. */
export const STALE_GAME_CODES = new Set(['game_changed', 'no_active_game', 'game_already_started'])

export const useGameStore = defineStore('game', () => {
  const state = shallowRef<GameEnvelope | null>(null)
  const isLoading = ref(false)
  const error = shallowRef<Error | null>(null)
  /** Идёт запись действия: повторный тап и опрос не должны вмешаться. */
  const pending = ref<GameAction | null>(null)
  // Ответ опроса, начатого до действия, не должен затереть результат действия
  let version = 0

  const game = computed(() => state.value?.game ?? null)
  const rules = computed(() => state.value?.rules ?? null)
  const me = computed(() => state.value?.me ?? null)
  const myLine = computed(
    () => game.value?.players.find((p) => p.user_id === me.value?.user_id) ?? null,
  )
  const playersAtTable = computed(() => game.value?.players.filter((p) => p.in_game).length ?? 0)
  const totalBuyins = computed(
    () => game.value?.players.reduce((sum, p) => sum + p.buyin_count, 0) ?? 0,
  )

  async function refresh(): Promise<void> {
    if (pending.value) return
    const started = ++version
    isLoading.value = state.value === null
    try {
      const data = await gameService.current()
      if (started !== version) return
      state.value = data
      error.value = null
    } catch (e) {
      if (started !== version) return
      // Ошибка опроса при уже показанной игре — не повод прятать стол
      if (state.value === null) error.value = e instanceof Error ? e : new Error(String(e))
    } finally {
      if (started === version) isLoading.value = false
    }
  }

  /** `value` — фишки для выхода и добора, число закупов для закупа. */
  async function run(action: GameAction, value: number, target: ActionTarget): Promise<void> {
    if (pending.value) return
    pending.value = action
    version++
    try {
      const { operationId } = target
      // Без игры сервер ответит no_active_game: 0 не совпадает ни с одной игрой
      const gameId = target.gameId ?? 0
      const call = {
        start: () => gameService.start(),
        buyin: () => gameService.buyin(gameId, Math.max(1, value), operationId),
        quit: () => gameService.quit(gameId, value, operationId),
        ludoman: () => gameService.ludoman(gameId, value, operationId),
        end: () => gameService.end(gameId),
      }[action]
      state.value = await call()
      error.value = null
    } finally {
      pending.value = null
    }
  }

  function reset(): void {
    version++
    state.value = null
    error.value = null
    pending.value = null
    isLoading.value = false
  }
  registerResettable(reset)

  return {
    state,
    game,
    rules,
    me,
    myLine,
    playersAtTable,
    totalBuyins,
    isLoading,
    error,
    pending,
    refresh,
    run,
    reset,
  }
})
