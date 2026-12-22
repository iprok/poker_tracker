import { beforeEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { useGameStore } from '@/stores/game'
import { useTournamentStore } from '@/stores/tournament'
import type { GameEnvelope, TournamentEnvelope, TournamentStatus } from '@/types/api'
import AppNav from '../AppNav.vue'

const router = createRouter({
  history: createMemoryHistory(),
  routes: ['/', '/stats', '/club', '/tournaments'].map((path) => ({ path, component: {} })),
})

function tournamentWith(status: TournamentStatus): TournamentEnvelope {
  return {
    me: { user_id: 1, can_act: true, is_admin: false },
    tournament: {
      id: 1,
      created_at: '2026-01-01T18:00:00',
      start_time: null,
      end_time: null,
      is_shuffled: status === 'Active',
      duration: null,
      status,
      winners: [],
      total_players: 0,
      participants: [],
    },
  }
}

async function dots(variant: 'tabbar' | 'sidebar' = 'tabbar'): Promise<string[]> {
  const wrapper = mount(AppNav, { props: { variant }, global: { plugins: [router] } })
  await router.isReady()
  return wrapper.findAll('[data-testid="active-dot"]').map((d) => d.text())
}

describe('AppNav activity dots', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('shows nothing when no game or tournament is open', async () => {
    expect(await dots()).toEqual([])
  })

  it('marks the tournaments tab while registration is open', async () => {
    useTournamentStore().state = tournamentWith('Pending')
    expect(await dots()).toEqual(['открыта регистрация на турнир'])
  })

  it('marks the tournaments tab while the tournament runs, in the sidebar too', async () => {
    useTournamentStore().state = tournamentWith('Active')
    expect(await dots('sidebar')).toEqual(['идёт турнир'])
  })

  it('marks both tabs at once', async () => {
    useTournamentStore().state = tournamentWith('Active')
    useGameStore().state = { game: { id: 1 } } as unknown as GameEnvelope
    expect(await dots()).toEqual(['идёт игра', 'идёт турнир'])
  })
})
