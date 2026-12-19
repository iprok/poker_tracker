<script setup lang="ts">
import { onMounted } from 'vue'
import { ChevronRight, Crown, Users } from 'lucide-vue-next'
import StateView from '@/components/StateView.vue'
import TournamentStatusPill from '@/components/TournamentStatusPill.vue'
import CurrentTournament from '@/components/tournament/CurrentTournament.vue'
import { useAsyncState } from '@/composables/useAsyncState'
import { tournamentsService } from '@/services/tournamentsService'
import { formatDate } from '@/utils/format'

const { data, isLoading, error, isEmpty, run, retry } = useAsyncState(() =>
  tournamentsService.list(),
)
onMounted(run)

const MEDALS = ['text-gold', 'text-foreground', 'text-muted-foreground']
</script>

<template>
  <div class="flex flex-col gap-6 md:gap-8">
    <CurrentTournament @changed="run" />

    <section aria-labelledby="history-title" class="flex flex-col gap-3">
      <h2 id="history-title" class="text-lg font-bold">{{ $t('tournament.history') }}</h2>
      <StateView
        :is-loading="isLoading && !data"
        :error="error"
        :is-empty="isEmpty"
        :empty-text="$t('tournament.noHistory')"
        @retry="retry"
      >
        <ul class="grid gap-2 md:grid-cols-2 md:gap-4">
          <li v-for="t in data ?? []" :key="t.id">
            <RouterLink
              :to="`/tournaments/${t.id}`"
              class="flex min-h-full items-start gap-3 rounded-2xl border border-border bg-card/90 p-4 backdrop-blur-sm transition-colors hover:bg-secondary"
            >
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-2">
                  <h3 class="text-lg font-bold">{{ $t('tournament.title', { id: t.id }) }}</h3>
                  <TournamentStatusPill :status="t.status" />
                </div>
                <p class="mt-1 flex flex-wrap gap-x-3 text-sm text-muted-foreground">
                  <span>{{ formatDate(t.start_time ?? t.created_at) }}</span>
                  <span class="inline-flex items-center gap-1">
                    <Users class="size-4" aria-hidden="true" />
                    <span class="tabular-nums">{{ t.total_players }}</span>
                    <span class="sr-only">{{ $t('tournament.participantsSr') }}</span>
                  </span>
                  <span v-if="t.duration" class="tabular-nums">{{ t.duration }}</span>
                </p>
                <ol v-if="t.winners.length" class="mt-3 flex flex-col gap-1 text-sm">
                  <li v-for="(name, i) in t.winners" :key="name" class="flex items-center gap-2">
                    <Crown class="size-4 shrink-0" :class="MEDALS[i]" aria-hidden="true" />
                    <span class="sr-only">{{ $t('tournament.placeSr', { n: i + 1 }) }}</span>
                    <span class="truncate">{{ name }}</span>
                  </li>
                </ol>
              </div>
              <ChevronRight class="mt-1 size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
            </RouterLink>
          </li>
        </ul>
      </StateView>
    </section>
  </div>
</template>
