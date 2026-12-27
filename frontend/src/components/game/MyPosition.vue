<script setup lang="ts">
import StatCard from '@/components/StatCard.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import type { GamePlayer, GameRules } from '@/types/api'
import { formatMoney, formatSignedMoney, toneOf } from '@/utils/format'

defineProps<{ line: GamePlayer | null; rules: GameRules }>()
</script>

<template>
  <BaseCard>
    <CardTitle>{{ $t('game.position.title') }}</CardTitle>
    <div v-if="line" class="grid grid-cols-3 gap-2">
      <StatCard
        compact
        :value="formatMoney(line.buyin_amount, rules.currency)"
        :label="$t('game.position.buyins', { n: line.buyin_count })"
      />
      <StatCard
        compact
        :value="formatMoney(line.quit_amount, rules.currency)"
        :label="$t('game.position.quits', { n: line.quit_count })"
      />
      <StatCard
        compact
        :value="formatSignedMoney(line.balance, rules.currency)"
        :tone="toneOf(line.balance)"
        :label="line.in_game ? $t('game.position.atTable') : $t('game.position.left')"
      />
    </div>
    <p v-else class="text-sm text-muted-foreground">{{ $t('game.position.none') }}</p>
  </BaseCard>
</template>
