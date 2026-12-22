import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { ApiError } from '@/services/http'
import type { GameEnvelope } from '@/types/api'
import GameView from '../GameView.vue'

vi.mock('@/services/gameService', () => ({
  gameService: {
    current: vi.fn(),
    start: vi.fn(),
    buyin: vi.fn(),
    quit: vi.fn(),
    ludoman: vi.fn(),
    end: vi.fn(),
  },
}))
const { gameService } = await import('@/services/gameService')

function envelope(bankChips: number): GameEnvelope {
  return {
    rules: {
      chip_count: 3000,
      chip_value: 1,
      currency: 'EUR',
      quit_step: 1500,
      max_buyins: 10,
      max_quit_chips: 60000,
    },
    me: { user_id: 7, name: 'Dev1', can_act: true, is_admin: true },
    game: {
      id: 1,
      start_time: '2026-12-18T17:00:00Z',
      duration_seconds: 0,
      bank_chips: bankChips,
      bank_amount: bankChips / 3000,
      players: [
        {
          user_id: 7,
          name: 'Dev1',
          buyin_count: 1,
          buyin_chips: 3000,
          buyin_amount: 1,
          quit_count: 0,
          quit_chips: 0,
          quit_amount: 0,
          balance: -1,
          in_game: true,
        },
      ],
      ludoman_chips: 0,
      ludoman_amount: 0,
    },
  }
}

const lost = new ApiError(0, 'network_error', 'x')
const el = <T extends HTMLElement>(id: string) =>
  document.querySelector<T>(`[data-testid="${id}"]`)!

async function click(id: string): Promise<void> {
  el(id).click()
  await flushPromises()
}

async function slide(id: string, value: number): Promise<void> {
  const input = el<HTMLInputElement>(id)
  input.value = String(value)
  input.dispatchEvent(new Event('input'))
  await flushPromises()
}

async function openSheet(event: 'buyin' | 'quit') {
  const wrapper = mount(GameView, { attachTo: document.body })
  await flushPromises()
  wrapper.findComponent({ name: 'GameActionBar' }).vm.$emit(event)
  await flushPromises()
}

enableAutoUnmount(afterEach)

describe('GameView after a lost response', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    setActivePinia(createPinia())
    vi.mocked(gameService.current).mockResolvedValue(envelope(3000))
  })

  it('locks the buy-in amount and repeats the same request', async () => {
    vi.mocked(gameService.buyin).mockRejectedValueOnce(lost).mockResolvedValue(envelope(9000))
    await openSheet('buyin')
    await slide('buyin-slider', 2)
    await click('confirm-buyin')
    expect(el<HTMLInputElement>('buyin-slider').disabled).toBe(true)

    await click('confirm-buyin')
    const [first, second] = vi.mocked(gameService.buyin).mock.calls
    expect(first?.[1]).toBe(2)
    expect(second).toEqual(first)
  })

  it('unlocks the amount with a new operation once the server refuses', async () => {
    vi.mocked(gameService.buyin)
      .mockRejectedValueOnce(lost)
      .mockRejectedValueOnce(new ApiError(422, 'buyin_count_out_of_range', 'x'))
      .mockResolvedValue(envelope(6000))
    await openSheet('buyin')
    await click('confirm-buyin')
    await click('confirm-buyin')
    expect(el<HTMLInputElement>('buyin-slider').disabled).toBe(false)
    await click('confirm-buyin')
    const ids = vi.mocked(gameService.buyin).mock.calls.map((call) => call[2])
    expect(ids[1]).toBe(ids[0])
    expect(ids[2]).not.toBe(ids[0])
  })

  it('can repeat a quit that was recorded and already emptied the bank', async () => {
    vi.mocked(gameService.quit).mockRejectedValueOnce(lost).mockResolvedValue(envelope(0))
    await openSheet('quit')
    await slide('quit-slider', 3000)
    vi.mocked(gameService.current).mockResolvedValue(envelope(0))
    await click('confirm-quit')
    expect(el('ludoman-shortfall')).toBeNull()
    expect(el<HTMLInputElement>('quit-slider').disabled).toBe(true)

    await click('confirm-quit')
    const [first, second] = vi.mocked(gameService.quit).mock.calls
    expect(second).toEqual(first)
  })

  it('repeats a lost top-up with its own chips even if the shortfall changed', async () => {
    vi.mocked(gameService.ludoman).mockRejectedValueOnce(lost).mockResolvedValue(envelope(3000))
    await openSheet('quit')
    await slide('quit-slider', 4500)
    vi.mocked(gameService.current).mockResolvedValue(envelope(1500))
    await click('ludoman-topup')
    expect(el<HTMLInputElement>('quit-slider').disabled).toBe(true)

    await click('ludoman-topup')
    const [first, second] = vi.mocked(gameService.ludoman).mock.calls
    expect(first?.[1]).toBe(1500)
    expect(second).toEqual(first)
    expect(el<HTMLInputElement>('quit-slider').disabled).toBe(false)
  })
})
