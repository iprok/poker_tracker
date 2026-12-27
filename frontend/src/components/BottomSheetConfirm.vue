<script setup lang="ts">
import BottomSheet from './BottomSheet.vue'

withDefaults(
  defineProps<{
    open: boolean
    title: string
    text?: string
    errorText?: string
    confirmLabel?: string
    cancelLabel?: string
    danger?: boolean
    loading?: boolean
  }>(),
  {
    text: undefined,
    errorText: undefined,
    confirmLabel: undefined,
    cancelLabel: undefined,
    danger: false,
    loading: false,
  },
)

const emit = defineEmits<{ confirm: []; cancel: [] }>()
</script>

<template>
  <BottomSheet :open="open" :label="title" :locked="loading" @close="emit('cancel')">
    <h2 class="text-lg font-semibold text-balance text-foreground">{{ title }}</h2>
    <p v-if="text" class="mt-2 leading-relaxed text-pretty text-muted-foreground">{{ text }}</p>
    <p v-if="errorText" class="mt-3 text-destructive" role="alert">{{ errorText }}</p>
    <div class="mt-6 flex flex-col gap-2">
      <button
        type="button"
        data-testid="confirm"
        class="min-h-12 rounded-xl px-4 font-semibold transition-colors disabled:opacity-50"
        :class="
          danger
            ? 'bg-destructive text-background hover:bg-destructive/90'
            : 'bg-primary text-primary-foreground hover:bg-primary/90'
        "
        :disabled="loading"
        @click="emit('confirm')"
      >
        {{ loading ? $t('common.wait') : (confirmLabel ?? $t('common.confirm')) }}
      </button>
      <!-- Фокус по умолчанию на безопасной кнопке: случайный Enter не подтвердит действие -->
      <button
        type="button"
        data-testid="cancel"
        data-autofocus
        class="min-h-12 rounded-xl border border-border bg-secondary px-4 font-semibold text-foreground transition-colors hover:bg-background disabled:opacity-50"
        :disabled="loading"
        @click="emit('cancel')"
      >
        {{ cancelLabel ?? $t('common.cancel') }}
      </button>
    </div>
  </BottomSheet>
</template>
