<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Minus, Plus } from 'lucide-vue-next'
import BottomSheet from '@/components/BottomSheet.vue'
import type { GamePlayer, GameRules } from '@/types/api'
import { formatChips, formatMoney, formatSignedMoney, toneOf } from '@/utils/format'
import { chipsToMoney, ludomanShortfall, quitProblem } from '@/utils/game'

const props = defineProps<{
  open: boolean
  rules: GameRules
  bankChips: number
  line: GamePlayer | null
  loading: boolean
  errorText?: string
  isAdmin?: boolean
  /** Идёт добор от Ludoman: окно остаётся открытым, после добора выход проходит. */
  toppingUp?: boolean
  /** Ответ на запрос потерян: сумму менять нельзя, повторить можно только тот же запрос. */
  unanswered?: boolean
  /** То же для добора: фишки запроса, на который не пришёл ответ. */
  unansweredTopUp?: number | null
}>()
const emit = defineEmits<{ confirm: [chips: number]; cancel: []; ludoman: [chips: number] }>()

const chips = ref(0)
watch(
  () => props.open,
  (open) => {
    if (open) chips.value = 0
  },
)

// Потерянный выход мог записаться и уменьшить банк: проверка по банку помешала бы его повторить
const problem = computed(() =>
  props.unanswered ? null : quitProblem(chips.value, props.rules, props.bankChips),
)
const shortfall = computed(() =>
  props.unanswered ? 0 : ludomanShortfall(chips.value, props.rules, props.bankChips),
)
const topUpChips = computed(() => props.unansweredTopUp ?? shortfall.value)
// Шкала — на весь лимит выхода, а не до банка: у игрока бывает больше фишек, чем записано
const sliderMax = computed(() => props.rules.max_quit_chips)
const busy = computed(() => props.loading || !!props.toppingUp)
const amountLocked = computed(() => busy.value || !!props.unanswered || !!props.unansweredTopUp)
const money = computed(() => (problem.value ? 0 : chipsToMoney(chips.value, props.rules)))
const result = computed(() =>
  props.line ? props.line.quit_amount + money.value - props.line.buyin_amount : money.value,
)
const TONE = {
  primary: 'text-primary',
  destructive: 'text-destructive',
  default: 'text-foreground',
}

function step(direction: 1 | -1): void {
  const stepSize = props.rules.quit_step
  const next = Math.round((chips.value + direction * stepSize) / stepSize) * stepSize
  // Без верхней границы: у последнего игрока бывает больше фишек, чем записано в банке
  chips.value = Math.min(props.rules.max_quit_chips, Math.max(0, next))
}
</script>

<template>
  <BottomSheet :open="open" :label="$t('game.quit.title')" :locked="busy" @close="emit('cancel')">
    <h2 class="text-lg font-semibold text-balance">{{ $t('game.quit.title') }}</h2>
    <p class="mt-1 text-sm text-pretty text-muted-foreground">
      {{
        $t('game.quit.intro', {
          step: formatChips(rules.quit_step),
          bank: formatChips(bankChips),
          max: formatChips(rules.max_quit_chips),
        })
      }}
    </p>

    <div class="mt-4 text-center">
      <div class="text-3xl font-bold text-gold tabular-nums" data-testid="quit-chips">
        {{ formatChips(chips) }}
      </div>
      <div class="mt-1 text-sm text-muted-foreground">{{ $t('game.quit.onHand') }}</div>
    </div>

    <div class="mt-4 flex items-center gap-3">
      <button
        type="button"
        :aria-label="$t('game.less')"
        class="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border bg-secondary transition-colors hover:bg-card disabled:opacity-50"
        :disabled="amountLocked || chips <= 0"
        @click="step(-1)"
      >
        <Minus class="size-5" aria-hidden="true" />
      </button>
      <input
        v-model.number="chips"
        type="range"
        min="0"
        :max="sliderMax"
        :step="rules.quit_step"
        :aria-label="$t('game.quit.slider')"
        :aria-valuetext="$t('game.chipsValue', { chips: formatChips(chips) })"
        data-testid="quit-slider"
        class="h-12 min-w-0 flex-1 cursor-pointer accent-gold disabled:opacity-50"
        :disabled="amountLocked"
      />
      <button
        type="button"
        :aria-label="$t('game.more')"
        class="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border bg-secondary transition-colors hover:bg-card disabled:opacity-50"
        :disabled="amountLocked || chips >= rules.max_quit_chips"
        @click="step(1)"
      >
        <Plus class="size-5" aria-hidden="true" />
      </button>
    </div>
    <div class="flex justify-between px-15 text-xs text-muted-foreground tabular-nums">
      <span>0</span>
      <span>{{ formatChips(sliderMax) }}</span>
    </div>

    <dl v-if="!unanswered" class="mt-4 flex flex-col gap-1 rounded-xl bg-secondary p-3 text-sm">
      <div class="flex justify-between gap-3">
        <dt class="text-muted-foreground">{{ $t('game.quit.payout') }}</dt>
        <dd class="font-semibold tabular-nums">{{ formatMoney(money, rules.currency) }}</dd>
      </div>
      <div class="flex justify-between gap-3">
        <dt class="text-muted-foreground">{{ $t('game.quit.result') }}</dt>
        <dd class="font-semibold tabular-nums" :class="TONE[toneOf(result)]">
          {{ formatSignedMoney(result, rules.currency) }}
        </dd>
      </div>
    </dl>
    <p v-if="problem" class="mt-2 text-sm text-destructive">{{ problem }}</p>
    <div
      v-if="shortfall > 0"
      class="mt-3 rounded-xl border border-gold/40 bg-gold/10 p-3 text-sm"
      data-testid="ludoman-shortfall"
    >
      <p class="text-pretty">
        <i18n-t keypath="game.quit.shortfall" scope="global">
          <template #chips>
            <b class="tabular-nums">{{ formatChips(shortfall) }}</b>
          </template>
        </i18n-t>
        <template v-if="!isAdmin">{{ ' ' + $t('game.quit.askAdmin') }}</template>
      </p>
      <button
        v-if="isAdmin"
        type="button"
        data-testid="ludoman-topup"
        class="mt-3 min-h-12 w-full rounded-xl border border-gold/50 bg-background px-4 font-semibold text-gold transition-colors hover:bg-gold/10 disabled:opacity-50"
        :disabled="busy"
        @click="emit('ludoman', topUpChips)"
      >
        {{
          toppingUp
            ? $t('game.quit.toppingUp')
            : $t('game.quit.topUp', {
                chips: formatChips(topUpChips),
                money: formatMoney(chipsToMoney(topUpChips, rules), rules.currency),
              })
        }}
      </button>
    </div>
    <p v-if="errorText" class="mt-2 text-destructive" role="alert">{{ errorText }}</p>

    <div class="mt-6 flex flex-col gap-2">
      <button
        type="button"
        data-testid="confirm-quit"
        class="min-h-12 rounded-xl bg-gold px-4 font-semibold text-gold-foreground transition-colors hover:bg-gold/90 disabled:opacity-50"
        :disabled="busy || !!problem"
        @click="emit('confirm', chips)"
      >
        {{
          loading
            ? $t('common.wait')
            : $t('game.quit.confirm', { chips: problem ? '…' : formatChips(chips) })
        }}
      </button>
      <button
        type="button"
        data-autofocus
        class="min-h-12 rounded-xl border border-border bg-secondary px-4 font-semibold text-foreground transition-colors hover:bg-background disabled:opacity-50"
        :disabled="busy"
        @click="emit('cancel')"
      >
        {{ $t('common.cancel') }}
      </button>
    </div>
  </BottomSheet>
</template>
