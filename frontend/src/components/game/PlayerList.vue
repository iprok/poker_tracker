<script setup lang="ts">
import { computed } from 'vue'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import type { GamePlayer, GameRules } from '@/types/api'
import { formatChips, formatMoney, formatSignedMoney, toneOf } from '@/utils/format'
import { sortPlayers } from '@/utils/game'

const props = defineProps<{
  players: GamePlayer[]
  rules: GameRules
  myId: number | null
  ludomanChips?: number
  ludomanAmount?: number
}>()
const sorted = computed(() => sortPlayers(props.players))
const TONE = {
  primary: 'text-primary',
  destructive: 'text-destructive',
  default: 'text-foreground',
}
</script>

<template>
  <BaseCard aria-labelledby="players-title">
    <CardTitle id="players-title">
      {{ $t('game.players.title') }}
      <template #hint>{{ players.length }}</template>
    </CardTitle>
    <p v-if="players.length === 0" class="text-sm text-muted-foreground">
      {{ $t('game.players.empty') }}
    </p>
    <ul v-else class="flex flex-col gap-2">
      <li
        v-for="player in sorted"
        :key="player.user_id"
        class="flex items-center gap-3 rounded-xl bg-secondary px-3 py-2.5"
        :class="player.user_id === myId ? 'ring-1 ring-primary/40' : undefined"
      >
        <PlayerAvatar
          :name="player.name"
          :photo-url="null"
          :player-id="String(player.user_id)"
          :size="40"
        />
        <div class="min-w-0 flex-1">
          <p class="truncate font-semibold">
            {{ player.name }}
            <span v-if="player.user_id === myId" class="text-xs font-normal text-muted-foreground">
              {{ $t('game.players.you') }}
            </span>
          </p>
          <p class="text-xs text-muted-foreground tabular-nums">
            {{ $t('game.buyinsCount', player.buyin_count) }} ·
            {{ formatMoney(player.buyin_amount, rules.currency) }}
            <template v-if="player.quit_count > 0">
              ·
              {{
                $t('game.players.cashedOut', {
                  amount: formatMoney(player.quit_amount, rules.currency),
                })
              }}
            </template>
          </p>
        </div>
        <span
          v-if="player.in_game"
          class="shrink-0 rounded-full border border-primary/40 bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary"
        >
          {{ $t('game.players.inGame') }}
        </span>
        <span v-else class="shrink-0 font-bold tabular-nums" :class="TONE[toneOf(player.balance)]">
          {{ formatSignedMoney(player.balance, rules.currency) }}
        </span>
      </li>
    </ul>
    <p
      v-if="ludomanChips"
      class="mt-2 flex items-center justify-between gap-3 rounded-xl border border-gold/30 bg-gold/5 px-3 py-2.5 text-sm"
    >
      <span>{{ $t('game.players.ludoman') }}</span>
      <span class="font-semibold whitespace-nowrap text-gold tabular-nums">
        {{ formatChips(ludomanChips) }} · {{ formatMoney(ludomanAmount ?? 0, rules.currency) }}
      </span>
    </p>
  </BaseCard>
</template>
