<script setup lang="ts">
import { computed } from 'vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import type { ClubPlayer } from '@/types/club'
import { barShare, formatSignedNumber } from '@/utils/club'
import { formatSignedMoney } from '@/utils/format'

const props = defineProps<{ players: ClubPlayer[]; currency: string; selectedId: number | null }>()
const emit = defineEmits<{ select: [player: ClubPlayer] }>()

const rows = computed(() => [...props.players].sort((a, b) => b.pl - a.pl))
const max = computed(() => Math.max(0, ...rows.value.map((p) => Math.abs(p.pl))))
</script>

<template>
  <BaseCard>
    <div class="mb-3 flex gap-4 text-xs text-muted-foreground">
      <span class="flex items-center gap-1.5"
        ><span class="size-2.5 rounded-sm bg-primary" />{{ $t('club.pnl.plus') }}</span
      >
      <span class="flex items-center gap-1.5"
        ><span class="size-2.5 rounded-sm bg-destructive" />{{ $t('club.pnl.minus') }}</span
      >
    </div>
    <ol class="flex flex-col">
      <li v-for="p in rows" :key="p.user_id">
        <button
          type="button"
          class="grid min-h-9 w-full grid-cols-[6.5rem_minmax(0,1fr)] items-center gap-2 rounded-lg px-1 text-left transition-colors hover:bg-secondary sm:grid-cols-[11rem_minmax(0,1fr)]"
          :class="p.user_id === selectedId ? 'bg-secondary' : undefined"
          :aria-label="`${p.name}: ${formatSignedMoney(p.pl, currency)}`"
          @click="emit('select', p)"
        >
          <span class="truncate text-right text-xs sm:text-sm">{{ p.name }}</span>
          <span class="grid grid-cols-2 items-center" aria-hidden="true">
            <!-- Левая половина — минус, правая — плюс; подпись у конца полосы -->
            <span class="flex items-center justify-end gap-1 border-r border-border">
              <template v-if="p.pl < 0">
                <span
                  class="text-[10px] whitespace-nowrap text-muted-foreground tabular-nums sm:text-xs"
                >
                  {{ formatSignedNumber(p.pl) }}
                </span>
                <span
                  class="h-3.5 rounded-l-sm bg-destructive"
                  :style="{ width: `${Math.max(2, barShare(-p.pl, max) * 0.6)}%` }"
                />
              </template>
            </span>
            <span class="flex items-center gap-1">
              <template v-if="p.pl >= 0">
                <span
                  class="h-3.5 rounded-r-sm bg-primary"
                  :style="{ width: `${Math.max(2, barShare(p.pl, max) * 0.6)}%` }"
                />
                <span
                  class="text-[10px] whitespace-nowrap text-muted-foreground tabular-nums sm:text-xs"
                >
                  {{ formatSignedNumber(p.pl) }}
                </span>
              </template>
            </span>
          </span>
        </button>
      </li>
    </ol>
  </BaseCard>
</template>
