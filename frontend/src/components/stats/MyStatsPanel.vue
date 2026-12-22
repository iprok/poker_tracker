<script setup lang="ts">
import { computed } from 'vue'
import { Coins, Trophy } from 'lucide-vue-next'
import { useI18n } from 'vue-i18n'
import StatCard from '@/components/StatCard.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import { useMyStatsStore } from '@/stores/myStats'
import {
  formatAverage,
  formatDate,
  formatDuration,
  formatMoney,
  formatPercent,
  formatSignedMoney,
  toneOf,
} from '@/utils/format'
import { PODIUM_RANK, roiHistory, type CashGameResult } from '@/utils/stats'
import RoiChart from './RoiChart.vue'

defineProps<{ currency: string }>()

const my = useMyStatsStore()
const { t } = useI18n()

const RECENT_LIMIT = 10
const recent = computed(() => my.tournamentResults.slice(0, RECENT_LIMIT))
const roiPoints = computed(() => roiHistory(my.cashActions))

function recordLabel(label: string, game: CashGameResult | null): string {
  if (!game) return label
  return t('stats.my.recordOn', {
    label,
    date: formatDate(new Date(game.start * 1000).toISOString()),
  })
}
</script>

<template>
  <div class="grid gap-4 md:grid-cols-2 md:gap-6">
    <BaseCard class="flex flex-col gap-4" aria-labelledby="my-cash-title">
      <h2 id="my-cash-title" class="flex items-center gap-2 text-lg font-semibold">
        <Coins class="size-5 text-gold" aria-hidden="true" />
        {{ t('stats.my.cashTitle') }}
      </h2>
      <p v-if="my.cash.gamesPlayed === 0" class="text-sm text-muted-foreground">
        {{ t('stats.my.cashEmpty') }}
      </p>
      <template v-else>
        <div class="grid grid-cols-2 gap-2">
          <StatCard
            compact
            :value="formatSignedMoney(my.cash.profit, currency)"
            :tone="toneOf(my.cash.profit)"
            :label="t('stats.card.profit')"
          />
          <StatCard
            compact
            :value="formatPercent(my.cash.roi)"
            :tone="toneOf(my.cash.roi)"
            :label="t('stats.card.roi')"
          />
          <StatCard compact :value="my.cash.gamesPlayed" :label="t('stats.card.games')" />
          <StatCard
            compact
            :value="formatMoney(my.cash.totalBuyin, currency)"
            :label="t('stats.card.buyins', { avg: formatAverage(my.cash.avgBuyinsPerGame) })"
          />
          <StatCard
            compact
            :value="my.cashStreak.current"
            :tone="my.cashStreak.current > 0 ? 'primary' : 'default'"
            :label="t('stats.my.cashStreak')"
          />
          <StatCard compact :value="my.cashStreak.best" :label="t('stats.my.cashBestStreak')" />
          <StatCard
            compact
            :value="
              my.records.biggestWin
                ? formatSignedMoney(my.records.biggestWin.net, currency)
                : t('common.noValue')
            "
            :tone="my.records.biggestWin ? 'primary' : 'default'"
            :label="recordLabel(t('stats.my.biggestWin'), my.records.biggestWin)"
          />
          <StatCard
            compact
            :value="
              my.records.biggestLoss
                ? formatSignedMoney(my.records.biggestLoss.net, currency)
                : t('common.noValue')
            "
            :tone="my.records.biggestLoss ? 'destructive' : 'default'"
            :label="recordLabel(t('stats.my.biggestLoss'), my.records.biggestLoss)"
          />
        </div>
        <div>
          <h3 class="mb-2 text-base font-semibold">{{ t('stats.card.roiByDay') }}</h3>
          <RoiChart :points="roiPoints" />
        </div>
      </template>
    </BaseCard>

    <BaseCard class="flex flex-col gap-4" aria-labelledby="my-tournament-title">
      <h2 id="my-tournament-title" class="flex items-center gap-2 text-lg font-semibold">
        <Trophy class="size-5 text-gold" aria-hidden="true" />
        {{ t('stats.my.tournamentsTitle') }}
      </h2>
      <p v-if="my.tournament.played === 0" class="text-sm text-muted-foreground">
        {{ t('stats.my.tournamentsEmpty') }}
      </p>
      <template v-else>
        <div class="grid grid-cols-2 gap-2">
          <StatCard compact :value="my.tournament.played" :label="t('stats.my.played')" />
          <StatCard
            compact
            :value="my.tournament.wins"
            :tone="my.tournament.wins > 0 ? 'primary' : 'default'"
            :label="t('stats.my.wins')"
          />
          <StatCard
            compact
            :value="my.tournament.podiums"
            :label="
              t('stats.my.podiums', {
                rank: PODIUM_RANK,
                rate: formatPercent(my.tournament.podiumRate),
              })
            "
          />
          <StatCard
            compact
            :value="formatAverage(my.tournament.avgPlace)"
            :label="
              t('stats.my.avgPlace', { best: my.tournament.bestPlace ?? t('common.noValue') })
            "
          />
          <StatCard
            compact
            :value="formatPercent(my.tournament.avgOutlasted)"
            :label="t('stats.my.outlasted')"
          />
          <StatCard
            compact
            :value="
              my.tournament.avgDurationSeconds === null
                ? '—'
                : formatDuration(my.tournament.avgDurationSeconds)
            "
            :label="t('stats.my.avgDuration')"
          />
          <StatCard
            compact
            :value="my.tournamentStreak.current"
            :tone="my.tournamentStreak.current > 0 ? 'primary' : 'default'"
            :label="t('stats.my.winStreak')"
          />
          <StatCard
            compact
            :value="my.tournamentStreak.best"
            :label="t('stats.my.bestWinStreak')"
          />
        </div>
        <div>
          <h3 class="mb-2 text-base font-semibold">{{ t('stats.my.recent') }}</h3>
          <ol class="flex flex-col gap-2">
            <li v-for="r in recent" :key="r.tournament_id">
              <RouterLink
                :to="{ name: 'tournament-detail', params: { tournamentId: r.tournament_id } }"
                class="flex min-h-11 items-center gap-3 rounded-xl bg-secondary px-3 py-2.5 transition-colors hover:bg-background"
              >
                <span
                  class="w-8 shrink-0 text-center text-lg font-bold tabular-nums"
                  :class="r.rank <= PODIUM_RANK ? 'text-gold' : 'text-muted-foreground'"
                >
                  {{ r.rank }}
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block truncate font-semibold">{{
                    t('stats.my.tournamentName', { id: r.tournament_id })
                  }}</span>
                  <span class="block text-xs text-muted-foreground tabular-nums">
                    {{
                      t(
                        'stats.my.placeOf',
                        { date: formatDate(r.end_time), rank: r.rank, n: r.total_players },
                        r.total_players,
                      )
                    }}
                  </span>
                </span>
                <span
                  v-if="r.duration_seconds !== null"
                  class="shrink-0 text-sm text-muted-foreground tabular-nums"
                >
                  {{ formatDuration(r.duration_seconds) }}
                </span>
              </RouterLink>
            </li>
          </ol>
        </div>
      </template>
    </BaseCard>
  </div>
</template>
