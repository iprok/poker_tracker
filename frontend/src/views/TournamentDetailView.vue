<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import StateView from '@/components/StateView.vue'
import StatCard from '@/components/StatCard.vue'
import TournamentStatusPill from '@/components/TournamentStatusPill.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import { useAsyncState } from '@/composables/useAsyncState'
import { tournamentsService } from '@/services/tournamentsService'
import { formatDateTime, formatDuration } from '@/utils/format'
import { PARTICIPANT_STATUS, participantName, sortParticipants } from '@/utils/tournament'

const route = useRoute()
const id = computed(() => Number(route.params.tournamentId))
const { data, isLoading, error, run, retry } = useAsyncState(() =>
  tournamentsService.detail(id.value),
)
watch(id, run, { immediate: true })

const participants = computed(() => (data.value ? sortParticipants(data.value.participants) : []))

function rowClass(rank: number | null, status: string): string {
  if (rank !== null && rank <= 3)
    return rank === 1 ? 'border border-gold/50 bg-gold/10' : 'bg-secondary'
  return status === 'Eliminated' ? 'bg-secondary opacity-70' : 'bg-secondary'
}
</script>

<template>
  <StateView :is-loading="isLoading && !data" :error="error" :is-empty="false" @retry="retry">
    <div v-if="data" class="flex flex-col gap-4 md:gap-6">
      <BaseCard>
        <div class="flex items-center gap-3">
          <h2 class="text-2xl font-bold">{{ $t('tournament.title', { id: data.id }) }}</h2>
          <TournamentStatusPill :status="data.status" />
        </div>
        <div class="mt-4 grid grid-cols-2 gap-2 md:grid-cols-4">
          <StatCard
            compact
            :value="formatDateTime(data.created_at)"
            :label="$t('tournament.detail.registration')"
          />
          <StatCard
            compact
            :value="formatDateTime(data.start_time)"
            :label="$t('tournament.detail.start')"
          />
          <StatCard
            compact
            :value="formatDateTime(data.end_time)"
            :label="$t('tournament.detail.end')"
          />
          <StatCard
            compact
            :value="data.duration ?? $t('common.noValue')"
            :label="$t('tournament.detail.duration')"
          />
        </div>
      </BaseCard>

      <BaseCard aria-labelledby="participants-title">
        <CardTitle id="participants-title">
          {{ $t('tournament.detail.participants') }}
          <template #hint>{{ participants.length }}</template>
        </CardTitle>
        <p v-if="participants.length === 0" class="text-sm text-muted-foreground">
          {{ $t('tournament.detail.nobody') }}
        </p>
        <ol v-else class="flex flex-col gap-2">
          <li
            v-for="p in participants"
            :key="p.player_id"
            class="flex items-center gap-3 rounded-xl px-3 py-2.5"
            :class="rowClass(p.rank, p.status)"
          >
            <span
              class="w-6 shrink-0 text-center font-bold tabular-nums"
              :class="p.rank === 1 ? 'text-gold' : 'text-muted-foreground'"
            >
              {{ p.rank ?? $t('common.noValue') }}
            </span>
            <PlayerAvatar
              :name="participantName(p)"
              :photo-url="null"
              :player-id="String(p.player_id)"
              :size="36"
            />
            <div class="min-w-0 flex-1">
              <p class="truncate font-semibold">{{ participantName(p) }}</p>
              <p class="text-xs text-muted-foreground tabular-nums">
                {{ $t(PARTICIPANT_STATUS[p.status]) }}
                <template v-if="p.table_number !== null">
                  {{
                    $t('tournament.detail.seat', {
                      table: p.table_number,
                      seat: p.position_number ?? $t('common.noValue'),
                    })
                  }}
                </template>
              </p>
            </div>
            <span
              v-if="p.duration_seconds"
              class="shrink-0 text-sm text-muted-foreground tabular-nums"
              :title="$t('tournament.detail.timeInGame')"
            >
              {{ formatDuration(p.duration_seconds) }}
            </span>
          </li>
        </ol>
      </BaseCard>
    </div>
  </StateView>
</template>
