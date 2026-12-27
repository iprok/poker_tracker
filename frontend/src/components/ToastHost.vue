<script setup lang="ts">
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()
</script>

<template>
  <!-- Живой регион всегда в DOM, чтобы скринридер объявил новое сообщение (DESIGN §5a).
       Над таб-баром и нижними панелями действий (--toast-lift) с учётом safe-area; не перехватывает тапы. -->
  <div
    role="status"
    :style="{ '--toast-lift': `${toast.lift}px` }"
    aria-live="polite"
    data-testid="toast-host"
    class="px-safe pointer-events-none fixed inset-x-0 bottom-[calc(var(--spacing-nav)+var(--safe-bottom)+var(--toast-lift)+0.75rem)] z-40 flex justify-center md:bottom-[calc(var(--safe-bottom)+var(--toast-lift)+1.5rem)] md:left-64"
  >
    <Transition
      enter-active-class="transition-base"
      leave-active-class="transition-base"
      enter-from-class="translate-y-2 opacity-0"
      leave-to-class="opacity-0"
    >
      <p
        v-if="toast.current"
        :key="toast.current.id"
        data-testid="toast"
        class="max-w-sm rounded-xl border border-border bg-card px-4 py-3 text-center text-sm text-foreground"
      >
        {{ toast.current.text }}
      </p>
    </Transition>
  </div>
</template>
