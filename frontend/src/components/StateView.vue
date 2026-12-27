<script setup lang="ts">
import { computed } from 'vue'
import { ApiError } from '@/services/http'
import { errorMessage } from '@/utils/errorMessages'

const props = withDefaults(
  defineProps<{
    isLoading: boolean
    error: Error | null
    isEmpty: boolean
    emptyText?: string
    emptyActionLabel?: string
  }>(),
  { emptyText: undefined, emptyActionLabel: undefined },
)

const emit = defineEmits<{ retry: []; 'empty-action': [] }>()

// Пользователю показываем только текст по коду, а не message сервера
const message = computed(() =>
  props.error instanceof ApiError ? errorMessage(props.error.code) : errorMessage(null),
)
</script>

<template>
  <div
    v-if="isLoading"
    class="flex flex-col gap-2"
    role="status"
    :aria-label="$t('common.loading')"
  >
    <div v-for="n in 3" :key="n" class="h-20 animate-pulse rounded-xl bg-secondary" />
  </div>
  <div
    v-else-if="error"
    class="flex flex-col items-center gap-4 rounded-xl border border-destructive/40 bg-destructive/10 px-4 py-8 text-center"
    role="alert"
  >
    <p class="text-pretty text-foreground">{{ message }}</p>
    <button
      type="button"
      class="min-h-11 rounded-xl border border-border bg-secondary px-6 font-semibold text-foreground transition-colors hover:bg-card"
      @click="emit('retry')"
    >
      {{ $t('common.retry') }}
    </button>
  </div>
  <div
    v-else-if="isEmpty"
    class="flex flex-col items-center gap-4 rounded-xl border border-dashed border-border px-4 py-8 text-center"
  >
    <p class="text-pretty text-muted-foreground">{{ emptyText ?? $t('common.empty') }}</p>
    <button
      v-if="emptyActionLabel"
      type="button"
      class="min-h-11 rounded-xl bg-primary px-6 font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
      @click="emit('empty-action')"
    >
      {{ emptyActionLabel }}
    </button>
  </div>
  <slot v-else />
</template>
