<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import BottomSheetConfirm from '@/components/BottomSheetConfirm.vue'
import StateView from '@/components/StateView.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import BuyinSheet from '@/components/game/BuyinSheet.vue'
import GameActionBar from '@/components/game/GameActionBar.vue'
import GameSummary from '@/components/game/GameSummary.vue'
import LudomanSheet from '@/components/game/LudomanSheet.vue'
import MyPosition from '@/components/game/MyPosition.vue'
import PlayerList from '@/components/game/PlayerList.vue'
import QuitSheet from '@/components/game/QuitSheet.vue'
import { usePolling } from '@/composables/usePolling'
import { ApiError } from '@/services/http'
import { STALE_GAME_CODES, useGameStore, type ActionTarget, type GameAction } from '@/stores/game'
import { useToastStore } from '@/stores/toast'
import { errorText } from '@/utils/errorMessages'
import { newOperationId } from '@/utils/operationId'
import { useI18n } from 'vue-i18n'

// Другие игроки действуют со своих телефонов и через бота
const POLL_MS = 10000

const store = useGameStore()
const toast = useToastStore()
const sheet = ref<GameAction | null>(null)
const sheetError = ref<string | undefined>(undefined)
/** Игра и операция, для которых открыто окно; добор из окна выхода — своя операция. */
const target = ref<ActionTarget>({ gameId: null, operationId: newOperationId() })
let topUpOperationId = newOperationId()
/** Ответ на запрос потерян: до ответа сервера можно повторить только его, с той же суммой. */
const unanswered = ref(false)
const unansweredTopUp = ref<number | null>(null)

onMounted(() => void store.refresh())
usePolling(() => store.refresh(), POLL_MS)

const canAct = computed(() => store.me?.can_act ?? false)
const isAdmin = computed(() => store.me?.is_admin ?? false)

const { t } = useI18n()

const DONE: Record<GameAction, string> = {
  start: 'game.done.start',
  buyin: 'game.done.buyin',
  quit: 'game.done.quit',
  ludoman: 'game.done.ludoman',
  end: 'game.done.end',
}

function open(action: GameAction): void {
  sheetError.value = undefined
  target.value = { gameId: store.game?.id ?? null, operationId: newOperationId() }
  topUpOperationId = newOperationId()
  unanswered.value = false
  unansweredTopUp.value = null
  sheet.value = action
}

/**
 * `renew` — сервер ответил и ничего не записал: следующий тап — уже новая операция.
 * null — у действия нет ID операции (старт, завершение): их повтор сервер и так отклонит.
 * `keep` — ответа нет: повторять можно только тот же запрос.
 */
function failed(e: unknown, renew: (() => void) | null, keep?: () => void): void {
  void store.refresh()
  if (e instanceof ApiError && STALE_GAME_CODES.has(e.code)) {
    // Подтверждение было для другой игры: закрываем, игрок увидит новый экран и решит заново
    sheet.value = null
    toast.show(errorText(e))
    return
  }
  if (renew && e instanceof ApiError && e.status === 0) {
    // Ответа нет, но запрос мог дойти: ID операции оставляем, повтор не запишет его дважды
    keep?.()
    sheetError.value = t('game.view.noAnswer')
    return
  }
  renew?.()
  sheetError.value = errorText(e)
}

function close(): void {
  if (!store.pending) sheet.value = null
}

/** Добор из окна выхода: окно не закрываем, после добора тот же выход уже проходит. */
async function topUpFromQuit(chips: number): Promise<void> {
  sheetError.value = undefined
  try {
    await store.run('ludoman', chips, { ...target.value, operationId: topUpOperationId })
    topUpOperationId = newOperationId()
    unansweredTopUp.value = null
    toast.show(t(DONE.ludoman))
  } catch (e) {
    failed(
      e,
      () => {
        topUpOperationId = newOperationId()
        unansweredTopUp.value = null
      },
      () => (unansweredTopUp.value = chips),
    )
  }
}

async function confirm(action: GameAction, value = 0): Promise<void> {
  sheetError.value = undefined
  try {
    await store.run(action, value, target.value)
    sheet.value = null
    toast.show(t(DONE[action]))
  } catch (e) {
    const retriable = action === 'buyin' || action === 'quit' || action === 'ludoman'
    failed(
      e,
      retriable
        ? () => {
            target.value = { ...target.value, operationId: newOperationId() }
            unanswered.value = false
          }
        : null,
      () => (unanswered.value = true),
    )
  }
}

const endText = computed(() => {
  const left = store.playersAtTable
  const tail = t('game.view.endTail')
  if (left === 0) return tail
  return `${t('game.view.endPlayersLeft', left)} ${tail}`
})
</script>

<template>
  <div class="flex flex-col gap-4 md:gap-6" :class="store.game ? 'pb-24 md:pb-20' : undefined">
    <p
      v-if="store.me && !store.me.can_act"
      role="note"
      class="rounded-xl border border-gold/40 bg-gold/10 p-3 text-center text-sm text-gold"
    >
      {{ t('game.view.notMember') }}
    </p>

    <StateView
      :is-loading="store.isLoading && !store.state"
      :error="store.state ? null : store.error"
      :is-empty="false"
      @retry="store.refresh"
    >
      <template v-if="store.state && store.rules">
        <BaseCard
          v-if="!store.game"
          class="mx-auto flex w-full max-w-xl flex-col items-center gap-4 py-14 text-center"
        >
          <p class="text-6xl font-extrabold text-gold" aria-hidden="true">♠</p>
          <div>
            <h2 class="text-2xl font-bold text-balance">{{ t('game.view.idleTitle') }}</h2>
            <p class="mt-2 text-pretty text-muted-foreground">
              {{ t('game.view.idleText') }}
            </p>
          </div>
          <button
            type="button"
            data-testid="start"
            class="h-14 w-full max-w-xs rounded-xl bg-primary px-6 font-semibold text-primary-foreground shadow-lg shadow-primary/20 transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:shadow-none"
            :disabled="!canAct"
            @click="open('start')"
          >
            {{ t('game.view.start') }}
          </button>
        </BaseCard>

        <template v-else>
          <div class="grid items-start gap-4 md:gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div class="flex flex-col gap-4 md:gap-6">
              <GameSummary
                :game="store.game"
                :rules="store.rules"
                :players-at-table="store.playersAtTable"
                :total-buyins="store.totalBuyins"
              />
              <MyPosition :line="store.myLine" :rules="store.rules" />
            </div>
            <PlayerList
              :players="store.game.players"
              :rules="store.rules"
              :my-id="store.me?.user_id ?? null"
              :ludoman-chips="store.game.ludoman_chips"
              :ludoman-amount="store.game.ludoman_amount"
            />
          </div>
          <div class="flex flex-wrap justify-center gap-2">
            <button
              v-if="isAdmin"
              type="button"
              data-testid="ludoman"
              class="min-h-11 rounded-xl border border-gold/40 bg-secondary px-6 font-semibold text-gold transition-colors hover:bg-card disabled:opacity-50"
              :disabled="!canAct"
              @click="open('ludoman')"
            >
              {{ t('game.view.ludomanBuyin') }}
            </button>
            <button
              type="button"
              class="min-h-11 rounded-xl bg-secondary px-6 font-semibold text-destructive transition-colors hover:bg-card disabled:opacity-50"
              :disabled="!canAct"
              @click="open('end')"
            >
              {{ t('game.view.end') }}
            </button>
          </div>
          <GameActionBar
            :chip-count="store.rules.chip_count"
            :can-act="canAct"
            :can-quit="!!store.myLine"
            :busy="!!store.pending"
            @buyin="open('buyin')"
            @quit="open('quit')"
          />
        </template>

        <BottomSheetConfirm
          :open="sheet === 'start'"
          :title="t('game.view.startTitle')"
          :text="t('game.view.startText')"
          :confirm-label="t('game.view.start')"
          :loading="store.pending === 'start'"
          :error-text="sheetError"
          @confirm="confirm('start')"
          @cancel="close"
        />
        <BuyinSheet
          v-if="store.rules"
          :open="sheet === 'buyin'"
          :rules="store.rules"
          :line="store.myLine"
          :loading="store.pending === 'buyin'"
          :error-text="sheetError"
          :unanswered="unanswered"
          @confirm="(count) => confirm('buyin', count)"
          @cancel="close"
        />
        <BottomSheetConfirm
          :open="sheet === 'end'"
          :title="t('game.view.endTitle')"
          :text="endText"
          :confirm-label="t('game.view.end')"
          danger
          :loading="store.pending === 'end'"
          :error-text="sheetError"
          @confirm="confirm('end')"
          @cancel="close"
        />
        <QuitSheet
          v-if="store.game"
          :open="sheet === 'quit'"
          :rules="store.rules"
          :bank-chips="store.game.bank_chips"
          :line="store.myLine"
          :loading="store.pending === 'quit'"
          :topping-up="store.pending === 'ludoman'"
          :is-admin="isAdmin"
          :error-text="sheetError"
          :unanswered="unanswered"
          :unanswered-top-up="unansweredTopUp"
          @confirm="(chips) => confirm('quit', chips)"
          @ludoman="topUpFromQuit"
          @cancel="close"
        />
        <LudomanSheet
          v-if="store.game && isAdmin"
          :open="sheet === 'ludoman'"
          :rules="store.rules"
          :ludoman-chips="store.game.ludoman_chips"
          :loading="store.pending === 'ludoman'"
          :error-text="sheetError"
          :unanswered="unanswered"
          @confirm="(chips) => confirm('ludoman', chips)"
          @cancel="close"
        />
      </template>
    </StateView>
  </div>
</template>
