<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import type { ClubStats } from '@/types/club'
import { monthLabel, weekdayLabels, type Column } from '@/utils/club'
import { formatMoney } from '@/utils/format'
import ColumnChart from './ColumnChart.vue'

const props = defineProps<{ stats: ClubStats }>()
const a = computed(() => props.stats.activity)
const { t } = useI18n()
const evenings = (n: number): string => t('club.activity.evenings', n)

const months = computed<Column[]>(() =>
  a.value.months.map((m, index) => {
    const { short, year } = monthLabel(m.month, index)
    // Больше года месяцев не помещаются подписью под каждым столбцом на 360px
    const labelled = a.value.months.length <= 12 || index % 3 === 0 || year !== null
    return {
      key: m.month,
      value: m.buyin_sum,
      label: labelled ? short : '',
      sub: labelled ? year : null,
      detail: `${short} ${m.month.slice(0, 4)} — ${formatMoney(m.buyin_sum, props.stats.currency)}, ${evenings(m.evenings)}`,
    }
  }),
)
const weekdays = computed<Column[]>(() =>
  a.value.weekdays.map((n, i) => {
    const day = weekdayLabels()[i]
    return { key: String(i), value: n, label: day, detail: `${day} — ${evenings(n)}` }
  }),
)
// Сутки с полудня: игры вечерние, ночные часы — продолжение того же вечера
const hours = computed<Column[]>(() =>
  Array.from({ length: 24 }, (_, i) => (i + 12) % 24).map((h) => {
    const n = a.value.hours[h]
    const hh = String(h).padStart(2, '0')
    return {
      key: hh,
      value: n,
      label: h % 3 === 0 ? hh : '',
      detail: `${hh}:00–${hh}:59 — ${t('club.activity.buyins', n)}`,
    }
  }),
)
</script>

<template>
  <div class="grid gap-4 md:grid-cols-2">
    <BaseCard class="md:col-span-2">
      <CardTitle>{{ t('club.activity.monthsTitle') }}</CardTitle>
      <ColumnChart
        v-if="months.length"
        :columns="months"
        :label="t('club.activity.monthsLabel')"
        :height="180"
      />
      <p v-else class="text-sm text-muted-foreground">{{ t('club.activity.noData') }}</p>
    </BaseCard>
    <BaseCard>
      <CardTitle>{{ t('club.activity.weekdaysTitle') }}</CardTitle>
      <ColumnChart :columns="weekdays" :label="t('club.activity.weekdaysTitle')" />
    </BaseCard>
    <BaseCard>
      <CardTitle>{{ t('club.activity.hoursTitle') }}</CardTitle>
      <ColumnChart :columns="hours" :label="t('club.activity.hoursLabel')" />
    </BaseCard>
  </div>
</template>
