<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { barShare, type Column } from '@/utils/club'

const props = withDefaults(defineProps<{ columns: Column[]; label: string; height?: number }>(), {
  height: 160,
})

const { t } = useI18n()

const max = computed(() => Math.max(0, ...props.columns.map((c) => c.value)))
const peak = computed(() => props.columns.findIndex((c) => c.value === max.value && c.value > 0))
// По умолчанию выбран пик: у графика сразу есть подпись
const picked = ref<number | null>(null)
const selected = computed(() => picked.value ?? peak.value)
const detail = computed(() => props.columns[selected.value]?.detail ?? t('club.activity.noValue'))
</script>

<template>
  <figure class="flex flex-col gap-3">
    <figcaption class="min-h-5 text-sm text-muted-foreground tabular-nums" aria-live="polite">
      {{ detail }}
    </figcaption>
    <div
      class="flex items-end gap-0.5 sm:gap-1"
      :style="{ height: `${height}px` }"
      role="list"
      :aria-label="label"
    >
      <button
        v-for="(column, index) in columns"
        :key="column.key"
        type="button"
        role="listitem"
        :aria-label="column.detail"
        :aria-pressed="index === selected"
        class="group flex h-full min-w-0 flex-1 items-end"
        @click="picked = index"
      >
        <span
          class="w-full rounded-t-md transition-colors"
          :class="
            index === selected
              ? 'bg-gold'
              : index === peak
                ? 'bg-primary group-hover:bg-primary/80'
                : 'bg-primary/60 group-hover:bg-primary/80'
          "
          :style="{ height: `${Math.max(column.value > 0 ? 2 : 0, barShare(column.value, max))}%` }"
        />
      </button>
    </div>
    <div class="flex gap-0.5 sm:gap-1" aria-hidden="true">
      <span
        v-for="column in columns"
        :key="column.key"
        class="flex min-w-0 flex-1 flex-col items-center overflow-visible text-[10px] leading-tight whitespace-nowrap text-muted-foreground sm:text-xs"
      >
        <span>{{ column.label }}</span>
        <span v-if="column.sub">{{ column.sub }}</span>
      </span>
    </div>
  </figure>
</template>
