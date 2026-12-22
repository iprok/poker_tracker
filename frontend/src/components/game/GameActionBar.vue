<script setup lang="ts">
import { useTemplateRef } from 'vue'
import { useBottomPanel } from '@/composables/useBottomPanel'
import { formatChips } from '@/utils/format'

defineProps<{ chipCount: number; canAct: boolean; canQuit: boolean; busy: boolean }>()
const emit = defineEmits<{ buyin: []; quit: [] }>()
useBottomPanel(useTemplateRef<HTMLElement>('bar'))
</script>

<template>
  <!-- Основные действия — внизу, одной рукой; на мобильном над таб-баром -->
  <div
    ref="bar"
    class="px-safe fixed inset-x-0 bottom-[calc(var(--spacing-nav)+var(--safe-bottom))] z-20 border-t border-border bg-background py-3 md:bottom-0 md:left-64 md:px-6 md:pb-[calc(var(--safe-bottom)+0.75rem)] lg:px-10"
  >
    <div class="mx-auto grid max-w-md grid-cols-2 gap-2">
      <button
        type="button"
        data-testid="buyin"
        class="h-14 rounded-xl bg-primary px-4 font-semibold text-primary-foreground shadow-lg shadow-primary/20 transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:shadow-none"
        :disabled="!canAct || busy"
        @click="emit('buyin')"
      >
        {{ $t('game.actionBar.buyin') }}
        <span class="font-normal tabular-nums opacity-80">+{{ formatChips(chipCount) }}</span>
      </button>
      <button
        type="button"
        data-testid="quit"
        class="h-14 rounded-xl border border-gold/40 bg-gold/10 px-4 font-semibold text-gold transition-colors hover:bg-gold/20 disabled:opacity-50"
        :disabled="!canAct || !canQuit || busy"
        @click="emit('quit')"
      >
        {{ $t('game.actionBar.quit') }}
      </button>
    </div>
  </div>
</template>
