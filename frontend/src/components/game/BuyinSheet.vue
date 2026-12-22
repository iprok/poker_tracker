<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Minus, Plus } from 'lucide-vue-next'
import BottomSheet from '@/components/BottomSheet.vue'
import type { GamePlayer, GameRules } from '@/types/api'
import { formatChips, formatMoney } from '@/utils/format'

const props = defineProps<{
  open: boolean
  rules: GameRules
  line: GamePlayer | null
  loading: boolean
  errorText?: string
  /** Ответ на запрос потерян: сумму менять нельзя, повторить можно только тот же запрос. */
  unanswered?: boolean
}>()
const emit = defineEmits<{ confirm: [count: number]; cancel: [] }>()

const count = ref(1)
watch(
  () => props.open,
  (open) => {
    if (open) count.value = 1
  },
)

const max = computed(() => Math.max(1, props.rules.max_buyins))
const chips = computed(() => count.value * props.rules.chip_count)
const money = computed(() => count.value * props.rules.chip_value)
const totalCount = computed(() => (props.line?.buyin_count ?? 0) + count.value)
const totalMoney = computed(() => (props.line?.buyin_amount ?? 0) + money.value)

function step(direction: 1 | -1): void {
  count.value = Math.min(max.value, Math.max(1, count.value + direction))
}
</script>

<template>
  <BottomSheet
    :open="open"
    :label="$t('game.buyin.title')"
    :locked="loading"
    @close="emit('cancel')"
  >
    <h2 class="text-lg font-semibold text-balance">{{ $t('game.buyin.title') }}</h2>
    <p class="mt-1 text-sm text-pretty text-muted-foreground">
      {{
        $t('game.buyin.range', {
          min: formatChips(rules.chip_count),
          max: formatChips(max * rules.chip_count),
          step: formatChips(rules.chip_count),
          price: formatMoney(rules.chip_value, rules.currency),
        })
      }}
    </p>

    <div class="mt-4 text-center">
      <div class="text-3xl font-bold text-gold tabular-nums" data-testid="buyin-chips">
        {{ formatChips(chips) }}
      </div>
      <div class="mt-1 text-sm text-muted-foreground tabular-nums">
        {{ formatMoney(money, rules.currency) }} · {{ $t('game.buyinsCount', count) }}
      </div>
    </div>

    <div class="mt-4 flex items-center gap-3">
      <button
        type="button"
        :aria-label="$t('game.less')"
        class="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border bg-secondary transition-colors hover:bg-card disabled:opacity-50"
        :disabled="loading || unanswered || count <= 1"
        @click="step(-1)"
      >
        <Minus class="size-5" aria-hidden="true" />
      </button>
      <input
        v-model.number="count"
        type="range"
        min="1"
        :max="max"
        step="1"
        :aria-label="$t('game.buyin.size')"
        :aria-valuetext="$t('game.chipsValue', { chips: formatChips(chips) })"
        data-testid="buyin-slider"
        class="h-12 min-w-0 flex-1 cursor-pointer accent-gold disabled:opacity-50"
        :disabled="loading || unanswered"
      />
      <button
        type="button"
        :aria-label="$t('game.more')"
        class="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border bg-secondary transition-colors hover:bg-card disabled:opacity-50"
        :disabled="loading || unanswered || count >= max"
        @click="step(1)"
      >
        <Plus class="size-5" aria-hidden="true" />
      </button>
    </div>
    <div class="flex justify-between px-15 text-xs text-muted-foreground tabular-nums">
      <span>{{ formatChips(rules.chip_count) }}</span>
      <span>{{ formatChips(max * rules.chip_count) }}</span>
    </div>

    <dl v-if="!unanswered" class="mt-4 flex flex-col gap-1 rounded-xl bg-secondary p-3 text-sm">
      <div class="flex justify-between gap-3">
        <dt class="text-muted-foreground">{{ $t('game.buyin.total') }}</dt>
        <dd class="font-semibold tabular-nums">
          {{ totalCount }} · {{ formatMoney(totalMoney, rules.currency) }}
        </dd>
      </div>
    </dl>
    <p v-if="errorText" class="mt-2 text-destructive" role="alert">{{ errorText }}</p>

    <div class="mt-6 flex flex-col gap-2">
      <button
        type="button"
        data-testid="confirm-buyin"
        class="min-h-12 rounded-xl bg-gold px-4 font-semibold text-gold-foreground transition-colors hover:bg-gold/90 disabled:opacity-50"
        :disabled="loading"
        @click="emit('confirm', count)"
      >
        {{
          loading
            ? $t('common.wait')
            : $t('game.buyin.confirm', {
                chips: formatChips(chips),
                money: formatMoney(money, rules.currency),
              })
        }}
      </button>
      <button
        type="button"
        data-autofocus
        class="min-h-12 rounded-xl border border-border bg-secondary px-4 font-semibold text-foreground transition-colors hover:bg-background disabled:opacity-50"
        :disabled="loading"
        @click="emit('cancel')"
      >
        {{ $t('common.cancel') }}
      </button>
    </div>
  </BottomSheet>
</template>
