<script setup lang="ts">
import type { TournamentStatus } from '@/types/api'
import { TOURNAMENT_STATUS } from '@/utils/tournament'

defineProps<{ status: TournamentStatus }>()
</script>

<template>
  <span
    class="inline-flex shrink-0 items-center rounded-full border px-3 py-1 text-xs font-semibold"
    :class="TOURNAMENT_STATUS[status].tone"
  >
    {{ $t(TOURNAMENT_STATUS[status].label) }}
  </span>
</template>
