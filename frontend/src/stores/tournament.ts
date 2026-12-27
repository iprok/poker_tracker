import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import {
  tournamentControlService,
  type TournamentTarget,
} from '@/services/tournamentControlService'
import type { TournamentEnvelope, TournamentParticipant } from '@/types/api'
import { registerResettable } from './registry'

export type TournamentAction = 'start' | 'join' | 'leave' | 'shuffle' | 'kick' | 'end'

/** Текущий (открытый) турнир и действия с ним. История турниров — отдельно, через useAsyncState. */
export const useTournamentStore = defineStore('tournament', () => {
  const state = shallowRef<TournamentEnvelope | null>(null)
  const isLoading = ref(false)
  const error = shallowRef<Error | null>(null)
  const pending = ref<TournamentAction | null>(null)
  // Ответ опроса, начатого до действия, не должен затереть результат действия
  let version = 0

  const tournament = computed(() => state.value?.tournament ?? null)
  const me = computed(() => state.value?.me ?? null)
  const participants = computed(() => tournament.value?.participants ?? [])
  const myEntry = computed<TournamentParticipant | null>(
    () => participants.value.find((p) => p.telegram_id === me.value?.user_id) ?? null,
  )
  const inGame = computed(() => participants.value.filter((p) => p.status === 'Active'))
  const registrationOpen = computed(() => tournament.value?.status === 'Pending')
  const running = computed(() => tournament.value?.status === 'Active')
  /** Что сейчас на экране: запоминается при открытии подтверждения. Без турнира — null. */
  const target = computed<TournamentTarget | null>(() =>
    tournament.value
      ? {
          tournament_id: tournament.value.id,
          stage: tournament.value.status === 'Active' ? 'running' : 'registration',
        }
      : null,
  )

  async function refresh(): Promise<void> {
    if (pending.value) return
    const started = ++version
    isLoading.value = state.value === null
    try {
      const data = await tournamentControlService.current()
      if (started !== version) return
      state.value = data
      error.value = null
    } catch (e) {
      if (started !== version) return
      if (state.value === null) error.value = e instanceof Error ? e : new Error(String(e))
    } finally {
      if (started === version) isLoading.value = false
    }
  }

  /** `expected` — `target` на момент открытия подтверждения; не нужен только для старта. */
  async function run(
    action: TournamentAction,
    expected: TournamentTarget | null,
    telegramId?: number,
  ): Promise<void> {
    if (pending.value) return
    pending.value = action
    version++
    try {
      if (action === 'start') {
        state.value = await tournamentControlService.start()
      } else {
        // Турнира не было: сервер ответит tournament_changed
        const body = expected ?? { tournament_id: 0, stage: 'registration' as const }
        if (action === 'kick') {
          if (telegramId === undefined) throw new Error('kick needs a telegramId')
          state.value = await tournamentControlService.kick(telegramId, body)
        } else {
          state.value = await tournamentControlService[action](body)
        }
      }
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
    tournament,
    me,
    participants,
    myEntry,
    inGame,
    registrationOpen,
    running,
    target,
    isLoading,
    error,
    pending,
    refresh,
    run,
    reset,
  }
})
