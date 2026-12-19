<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import StatCard from '@/components/StatCard.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import type { ClubStats } from '@/types/club'
import { barShare } from '@/utils/club'
import { formatAverage, formatChips, formatMoney, formatSignedMoney, toneOf } from '@/utils/format'

const props = defineProps<{ stats: ClubStats }>()
const { t } = useI18n()
const o = computed(() => props.stats.overview)
const c = computed(() => props.stats.currency)

const bank = computed(() => {
  const rows = [
    { label: t('club.overview.bank.buyins'), value: o.value.buyin_sum, color: 'bg-gold' },
    {
      label: t('club.overview.bank.ludoman'),
      value: o.value.ludoman_sum,
      color: 'bg-muted-foreground',
    },
    { label: t('club.overview.bank.quits'), value: o.value.quit_sum, color: 'bg-primary' },
    { label: t('club.overview.bank.left'), value: o.value.bank_left, color: 'bg-destructive' },
  ]
  const max = Math.max(...rows.map((r) => r.value))
  return rows.map((r) => ({ ...r, share: barShare(r.value, max) }))
})
</script>

<template>
  <div class="flex flex-col gap-4">
    <p class="text-pretty text-muted-foreground">
      {{
        t('club.overview.summary', {
          players: formatChips(o.players),
          buyins: formatChips(o.buyin_count),
          quits: formatChips(o.quit_count),
          perEvening: formatAverage(o.avg_players_per_evening),
          bank: formatMoney(o.avg_bank_per_evening, c),
        })
      }}
    </p>
    <div class="grid grid-cols-2 gap-2 md:grid-cols-4">
      <div class="col-span-2 rounded-xl border border-gold/50 bg-gold/10 p-4 md:col-span-1">
        <p class="text-2xl leading-none font-bold text-gold tabular-nums">
          {{ formatMoney(o.buyin_sum, c) }}
        </p>
        <p class="mt-2 text-sm text-muted-foreground">{{ t('club.overview.buyinSum') }}</p>
      </div>
      <StatCard :value="formatMoney(o.quit_sum, c)" :label="t('club.overview.quitSum')" compact />
      <StatCard
        :value="formatSignedMoney(o.players_pl, c)"
        :tone="toneOf(o.players_pl)"
        :label="t('club.overview.playersPl')"
        compact
      />
      <StatCard
        :value="o.evenings"
        :label="t('club.overview.evenings', { games: o.games }, o.evenings)"
      />
      <StatCard :value="o.players" :label="t('club.overview.players', o.players)" />
      <StatCard
        :value="formatChips(o.operations)"
        :label="t('club.overview.operations', o.operations)"
      />
      <StatCard
        :value="formatAverage(o.avg_buyins_per_player_game)"
        :label="t('club.overview.buyinsPerPlayerGame')"
      />
      <StatCard :value="formatMoney(o.avg_buyin, c)" :label="t('club.overview.avgBuyin')" compact />
    </div>

    <BaseCard>
      <CardTitle>{{ t('club.overview.bank.title') }}</CardTitle>
      <dl class="flex flex-col gap-3">
        <div
          v-for="row in bank"
          :key="row.label"
          class="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1"
        >
          <dt class="text-sm">{{ row.label }}</dt>
          <dd class="text-sm font-semibold tabular-nums">{{ formatMoney(row.value, c) }}</dd>
          <div
            class="col-span-2 h-2.5 overflow-hidden rounded-full bg-secondary"
            aria-hidden="true"
          >
            <div
              class="h-full rounded-full"
              :class="row.color"
              :style="{ width: `${row.share}%` }"
            />
          </div>
        </div>
      </dl>
      <p class="mt-4 text-xs text-pretty text-muted-foreground">
        {{ t('club.overview.bank.note') }}
      </p>
    </BaseCard>
  </div>
</template>
