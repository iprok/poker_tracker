<script setup lang="ts">
import BottomSheet from '@/components/BottomSheet.vue'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import StatCard from '@/components/StatCard.vue'
import type { ClubPlayer } from '@/types/club'
import { formatMoney, formatPercent, formatSignedMoney, toneOf } from '@/utils/format'

defineProps<{ player: ClubPlayer | null; currency: string; rank: number | null }>()
const emit = defineEmits<{ close: [] }>()
</script>

<template>
  <BottomSheet :open="!!player" :label="player?.name ?? $t('club.player')" @close="emit('close')">
    <template v-if="player">
      <div class="flex items-center gap-3">
        <PlayerAvatar :name="player.name" :photo-url="null" :player-id="String(player.user_id)" />
        <div class="min-w-0">
          <h2 class="truncate text-lg font-semibold">{{ player.name }}</h2>
          <p class="text-sm text-muted-foreground">
            <template v-if="rank">{{ $t('club.playerSheet.rank', { rank }) }} · </template
            >{{ $t('club.games', player.games) }}, {{ $t('club.evenings', player.evenings) }}
          </p>
        </div>
      </div>
      <div class="mt-4 grid grid-cols-2 gap-2">
        <StatCard
          compact
          :value="formatSignedMoney(player.pl, currency)"
          :tone="toneOf(player.pl)"
          label="P/L"
        />
        <StatCard
          compact
          :value="formatPercent(player.roi)"
          :tone="toneOf(player.roi)"
          label="ROI"
        />
        <StatCard
          compact
          :value="formatMoney(player.buyin_sum, currency)"
          :label="`${$t('club.playerSheet.buyins')} · ${player.buyin_count}`"
        />
        <StatCard
          compact
          :value="formatMoney(player.quit_sum, currency)"
          :label="`${$t('club.playerSheet.quits')} · ${player.quit_count}`"
        />
        <StatCard
          compact
          :value="formatPercent(player.win_rate)"
          :label="$t('club.playerSheet.winRate')"
        />
        <StatCard
          compact
          :value="formatMoney(player.buyin_per_game, currency)"
          :label="$t('club.playerSheet.buyinPerGame')"
        />
      </div>
      <button
        type="button"
        data-autofocus
        class="mt-6 min-h-12 w-full rounded-xl border border-border bg-secondary px-4 font-semibold transition-colors hover:bg-background"
        @click="emit('close')"
      >
        {{ $t('common.close') }}
      </button>
    </template>
  </BottomSheet>
</template>
