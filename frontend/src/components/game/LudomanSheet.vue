<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Minus, Plus } from 'lucide-vue-next'
import BottomSheet from '@/components/BottomSheet.vue'
import type { GameRules } from '@/types/api'
import { formatChips, formatMoney } from '@/utils/format'
import { t } from '@/i18n'
import { chipsToMoney } from '@/utils/game'

const props = defineProps<{
  open: boolean
  rules: GameRules
  ludomanChips: number
  loading: boolean
  errorText?: string
  /** Ответ на запрос потерян: сумму менять нельзя, повторить можно только тот же запрос. */
  unanswered?: boolean
}>()
const emit = defineEmits<{ confirm: [chips: number]; cancel: [] }>()

const chips = ref<number | ''>(0)
watch(
  () => props.open,
  (open) => {
    if (open) chips.value = props.rules.quit_step
  },
)

const value = computed(() => (chips.value === '' ? NaN : chips.value))
// Те же правила, что у /ludoman в боте: больше нуля и кратно шагу выхода
const problem = computed(() => {
  if (!Number.isInteger(value.value) || value.value <= 0) return t('game.problems.notPositive')
  if (value.value % props.rules.quit_step !== 0) {
    return t('game.problems.notMultiple', { step: formatChips(props.rules.quit_step) })
  }
  return null
})
const quick = computed(() => [1, 2, 3, 4].map((n) => n * props.rules.quit_step))

function step(direction: 1 | -1): void {
  const size = props.rules.quit_step
  const current = Number.isFinite(value.value) ? value.value : 0
  chips.value = Math.max(size, Math.round((current + direction * size) / size) * size)
}
</script>

<template>
  <BottomSheet
    :open="open"
    :label="$t('game.ludoman.title')"
    :locked="loading"
    @close="emit('cancel')"
  >
    <h2 class="text-lg font-semibold text-balance">{{ $t('game.ludoman.heading') }}</h2>
    <p class="mt-1 text-sm text-pretty text-muted-foreground">
      {{ $t('game.ludoman.intro') }}
      <template v-if="ludomanChips > 0">
        {{ $t('game.ludoman.already', { chips: formatChips(ludomanChips) }) }}
      </template>
    </p>

    <div class="mt-4 flex items-center gap-2">
      <button
        type="button"
        :aria-label="$t('game.less')"
        class="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border bg-secondary transition-colors hover:bg-card disabled:opacity-50"
        :disabled="loading || unanswered"
        @click="step(-1)"
      >
        <Minus class="size-5" aria-hidden="true" />
      </button>
      <input
        v-model.number="chips"
        type="number"
        inputmode="numeric"
        :min="rules.quit_step"
        :step="rules.quit_step"
        :aria-label="$t('game.chips')"
        data-testid="ludoman-chips"
        class="h-12 min-w-0 flex-1 rounded-xl border border-border bg-background px-3 text-center text-xl font-bold tabular-nums focus:border-gold focus:outline-none disabled:opacity-50"
        :disabled="loading || unanswered"
      />
      <button
        type="button"
        :aria-label="$t('game.more')"
        class="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border bg-secondary transition-colors hover:bg-card disabled:opacity-50"
        :disabled="loading || unanswered"
        @click="step(1)"
      >
        <Plus class="size-5" aria-hidden="true" />
      </button>
    </div>
    <div class="mt-3 grid grid-cols-4 gap-2">
      <button
        v-for="option in quick"
        :key="option"
        type="button"
        class="min-h-11 rounded-lg border text-sm font-semibold tabular-nums transition-colors disabled:opacity-50"
        :class="
          chips === option
            ? 'border-gold bg-gold/15 text-gold'
            : 'border-border bg-secondary hover:bg-card'
        "
        :disabled="loading || unanswered"
        @click="chips = option"
      >
        {{ formatChips(option) }}
      </button>
    </div>
    <p v-if="problem" class="mt-2 text-sm text-destructive">{{ problem }}</p>
    <p v-if="errorText" class="mt-2 text-destructive" role="alert">{{ errorText }}</p>

    <div class="mt-6 flex flex-col gap-2">
      <button
        type="button"
        data-testid="confirm-ludoman"
        class="min-h-12 rounded-xl bg-gold px-4 font-semibold text-gold-foreground transition-colors hover:bg-gold/90 disabled:opacity-50"
        :disabled="loading || !!problem"
        @click="emit('confirm', value)"
      >
        {{
          loading
            ? $t('common.wait')
            : problem
              ? $t('game.ludoman.confirmShort')
              : $t('game.ludoman.confirm', {
                  chips: formatChips(value),
                  money: formatMoney(chipsToMoney(value, rules), rules.currency),
                })
        }}
      </button>
      <button
        type="button"
        data-autofocus
        class="min-h-12 rounded-xl border border-border bg-secondary px-4 font-semibold transition-colors hover:bg-background disabled:opacity-50"
        :disabled="loading"
        @click="emit('cancel')"
      >
        {{ $t('common.cancel') }}
      </button>
    </div>
  </BottomSheet>
</template>
