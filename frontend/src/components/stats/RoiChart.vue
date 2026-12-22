<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { formatDate, formatPercent } from '@/utils/format'
import type { RoiPoint } from '@/utils/stats'

const props = defineProps<{ points: RoiPoint[] }>()
const { t } = useI18n()

const WIDTH = 320
const HEIGHT = 160
const PAD_Y = 12

const bounds = computed(() => {
  const values = props.points.map((p) => p.roi)
  // Ноль всегда в кадре: видно, где игрок уходит в плюс или минус
  const min = Math.min(0, ...values)
  const max = Math.max(0, ...values)
  return { min, max: max === min ? min + 1 : max }
})

function y(roi: number): number {
  const { min, max } = bounds.value
  return PAD_Y + ((max - roi) / (max - min)) * (HEIGHT - 2 * PAD_Y)
}

function x(index: number): number {
  const count = props.points.length
  return count <= 1 ? WIDTH / 2 : (index / (count - 1)) * WIDTH
}

const path = computed(() =>
  props.points
    .map((p, i) => `${i === 0 ? 'M' : 'L'}${x(i).toFixed(1)},${y(p.roi).toFixed(1)}`)
    .join(' '),
)
const area = computed(() =>
  props.points.length > 1
    ? `${path.value} L${WIDTH},${y(0).toFixed(1)} L0,${y(0).toFixed(1)} Z`
    : '',
)
const last = computed(() => props.points.at(-1) ?? null)
const summary = computed(() =>
  last.value
    ? t('stats.chart.summary', {
        date: formatDate(last.value.date),
        roi: formatPercent(last.value.roi),
        min: formatPercent(bounds.value.min),
        max: formatPercent(bounds.value.max),
      })
    : t('stats.chart.noData'),
)
</script>

<template>
  <figure class="flex flex-col gap-2">
    <p v-if="points.length === 0" class="py-10 text-center text-sm text-muted-foreground">
      {{ t('stats.chart.empty') }}
    </p>
    <template v-else>
      <div class="flex justify-between text-xs text-muted-foreground tabular-nums">
        <span>{{ t('stats.chart.max', { value: formatPercent(bounds.max) }) }}</span>
        <span>{{ t('stats.chart.min', { value: formatPercent(bounds.min) }) }}</span>
      </div>
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        preserveAspectRatio="none"
        class="h-40 w-full overflow-visible"
        role="img"
        :aria-label="summary"
      >
        <line
          x1="0"
          :x2="WIDTH"
          :y1="y(0)"
          :y2="y(0)"
          class="stroke-border"
          stroke-dasharray="4 4"
          vector-effect="non-scaling-stroke"
        />
        <path v-if="area" :d="area" class="fill-primary/10" />
        <path
          :d="path"
          fill="none"
          class="stroke-primary"
          stroke-width="2"
          stroke-linejoin="round"
          vector-effect="non-scaling-stroke"
        />
        <circle
          v-if="last"
          :cx="x(points.length - 1)"
          :cy="y(last.roi)"
          r="3.5"
          class="fill-gold"
        />
      </svg>
      <figcaption class="flex justify-between text-xs text-muted-foreground tabular-nums">
        <span>{{ formatDate(points[0].date) }}</span>
        <span v-if="last">{{ formatDate(last.date) }} · {{ formatPercent(last.roi) }}</span>
      </figcaption>
    </template>
  </figure>
</template>
