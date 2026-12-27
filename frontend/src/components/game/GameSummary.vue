<script setup lang="ts">
import { computed } from 'vue'
import StatCard from '@/components/StatCard.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import { useNow } from '@/composables/useNow'
import type { Game, GameRules } from '@/types/api'
import {
  formatChips,
  formatDuration,
  formatMoney,
  formatStarted,
  parseServerDate,
} from '@/utils/format'

const props = defineProps<{
  game: Game
  rules: GameRules
  playersAtTable: number
  totalBuyins: number
}>()

const now = useNow()
const elapsed = computed(
  () => (now.value - parseServerDate(props.game.start_time).getTime()) / 1000,
)
</script>

<template>
  <BaseCard aria-labelledby="game-title">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <p class="flex items-center gap-2 text-sm font-semibold text-primary">
          <span class="relative flex size-2.5" aria-hidden="true">
            <span
              class="absolute inline-flex size-full rounded-full bg-primary opacity-60 motion-safe:animate-ping"
            />
            <span class="relative inline-flex size-2.5 rounded-full bg-primary" />
          </span>
          {{ $t('game.summary.running') }}
        </p>
        <h2 id="game-title" class="mt-1 text-2xl font-bold">
          {{ $t('game.summary.title', { id: game.id }) }}
        </h2>
        <p class="mt-1 text-sm text-muted-foreground">
          {{ $t('game.summary.since', { date: formatStarted(game.start_time) }) }}
        </p>
      </div>
      <div class="shrink-0 text-right">
        <p class="text-xs text-muted-foreground">{{ $t('game.summary.duration') }}</p>
        <p class="text-2xl font-bold tabular-nums" data-testid="game-clock">
          {{ formatDuration(elapsed) }}
        </p>
      </div>
    </div>
    <div class="mt-5 grid grid-cols-3 gap-2">
      <StatCard
        compact
        :value="formatMoney(game.bank_amount, rules.currency)"
        :label="$t('game.summary.bank', { chips: formatChips(game.bank_chips) })"
      />
      <StatCard
        compact
        :value="playersAtTable"
        :label="$t('game.summary.atTable', { total: game.players.length })"
      />
      <StatCard compact :value="totalBuyins" :label="$t('game.summary.buyins')" />
    </div>
  </BaseCard>
</template>
