<script setup lang="ts">
defineProps<{
  value: string | number
  label: string
  /** Меньший размер числа для длинных значений вроде «123 / 45». */
  compact?: boolean
  /** Полная подпись для скринридеров (визуальное значение скрывается). */
  srText?: string
  /** Цвет значения: победы — primary, поражения — destructive. */
  tone?: 'default' | 'primary' | 'destructive'
}>()
</script>

<template>
  <div data-testid="stat-card" class="min-w-0 rounded-xl bg-secondary p-4">
    <div
      class="tabular leading-none font-bold break-words tabular-nums"
      :class="[
        compact ? 'text-xl sm:text-2xl' : 'text-2xl',
        tone === 'primary'
          ? 'text-primary'
          : tone === 'destructive'
            ? 'text-destructive'
            : 'text-foreground',
      ]"
      :aria-hidden="srText ? 'true' : undefined"
    >
      {{ value }}
    </div>
    <span v-if="srText" class="sr-only">{{ srText }}</span>
    <div class="mt-2 text-xs text-muted-foreground">{{ label }}</div>
  </div>
</template>
