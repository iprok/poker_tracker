<script setup lang="ts">
import { computed } from 'vue'
import BottomSheet from '@/components/BottomSheet.vue'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import StatCard from '@/components/StatCard.vue'
import type { PlayerRow } from '@/stores/stats'
import {
  formatAverage,
  formatMoney,
  formatPercent,
  formatSignedMoney,
  toneOf,
} from '@/utils/format'
import { inPeriod, roiHistory, type Period } from '@/utils/stats'
import RoiChart from './RoiChart.vue'

const props = defineProps<{ player: PlayerRow | null; period: Period; currency: string }>()
const emit = defineEmits<{ close: [] }>()

const points = computed(() =>
  props.player ? roiHistory(props.player.actions.filter((a) => inPeriod(a, props.period))) : [],
)
</script>

<template>
  <BottomSheet
    :open="!!player"
    :label="player?.name ?? $t('stats.player')"
    panel-class="max-h-[90dvh] overflow-y-auto"
    @close="emit('close')"
  >
    <template v-if="player">
      <div class="flex items-center gap-3">
        <PlayerAvatar :name="player.name" :photo-url="null" :player-id="String(player.userId)" />
        <div class="min-w-0">
          <h2 class="truncate text-lg font-semibold">{{ player.name }}</h2>
          <p class="text-sm text-muted-foreground">{{ $t('stats.periodHint') }}</p>
        </div>
      </div>
      <div class="mt-4 grid grid-cols-2 gap-2">
        <StatCard
          compact
          :value="formatSignedMoney(player.stats.profit, currency)"
          :tone="toneOf(player.stats.profit)"
          :label="$t('stats.card.profit')"
        />
        <StatCard
          compact
          :value="formatPercent(player.stats.roi)"
          :tone="toneOf(player.stats.roi)"
          :label="$t('stats.card.roi')"
        />
        <StatCard compact :value="player.stats.gamesPlayed" :label="$t('stats.card.games')" />
        <StatCard
          compact
          :value="formatMoney(player.stats.totalBuyin, currency)"
          :label="$t('stats.card.buyins', { avg: formatAverage(player.stats.avgBuyinsPerGame) })"
        />
      </div>
      <h3 class="mt-5 mb-2 text-base font-semibold">{{ $t('stats.card.roiByDay') }}</h3>
      <RoiChart :points="points" />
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
