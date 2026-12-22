<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import SegmentedControl from '@/components/SegmentedControl.vue'
import StateView from '@/components/StateView.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import ClubActivity from '@/components/club/ClubActivity.vue'
import ClubOverview from '@/components/club/ClubOverview.vue'
import ClubPlayerSheet from '@/components/club/ClubPlayerSheet.vue'
import ClubRating from '@/components/club/ClubRating.vue'
import ClubRecords from '@/components/club/ClubRecords.vue'
import ClubTops from '@/components/club/ClubTops.vue'
import PnlChart from '@/components/club/PnlChart.vue'
import SectionTitle from '@/components/club/SectionTitle.vue'
import { useAuthStore } from '@/stores/auth'
import { useClubStore, type ClubPeriod, type MinGames } from '@/stores/club'
import type { ClubPlayer } from '@/types/club'
import { formatDate } from '@/utils/format'

const club = useClubStore()
const auth = useAuthStore()
const { t } = useI18n()
onMounted(() => {
  if (!club.stats) void club.load()
})

const PERIODS = computed<{ value: ClubPeriod; label: string }[]>(() => [
  { value: 'all', label: t('club.period.all') },
  { value: 'year', label: t('club.period.year') },
  { value: 'custom', label: t('club.period.custom') },
])
const MIN_GAMES = computed<{ value: MinGames; label: string }[]>(() => [
  { value: '1', label: t('club.minGames.all') },
  { value: '5', label: '5+' },
  { value: '10', label: '10+' },
  { value: '15', label: '15+' },
])
const SECTIONS = computed(() => [
  { id: 'overview', label: t('club.sections.overview') },
  { id: 'rating', label: t('club.sections.rating') },
  { id: 'pnl', label: 'P/L' },
  { id: 'tops', label: t('club.sections.tops') },
  { id: 'records', label: t('club.sections.records') },
  { id: 'activity', label: t('club.sections.activity') },
])

const selected = ref<ClubPlayer | null>(null)
const rank = computed(() => {
  const s = selected.value
  if (!s || !club.stats) return null
  return club.stats.players.findIndex((p) => p.user_id === s.user_id) + 1 || null
})
const day = (iso: string | null): string =>
  iso ? formatDate(`${iso}T12:00:00`) : t('common.noValue')
const empty = computed(() => !!club.stats && club.stats.overview.evenings === 0)
const sampleNote = computed(() => {
  const total = club.stats?.players.length ?? 0
  return t('club.sampleNote', { min: club.minGames, shown: club.players.length, total })
})

function jump(id: string): void {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
</script>

<template>
  <div class="flex flex-col gap-6 md:gap-8">
    <BaseCard class="flex flex-col gap-3">
      <SegmentedControl v-model="club.preset" :options="PERIODS" :label="t('club.period.label')" />
      <div v-if="club.preset === 'custom'" class="grid grid-cols-2 gap-2">
        <label class="flex flex-col gap-1 text-xs text-muted-foreground">
          {{ t('club.period.from') }}
          <input
            v-model="club.customFrom"
            type="date"
            class="h-11 rounded-xl border border-border bg-background px-3 text-base text-foreground [color-scheme:dark]"
          />
        </label>
        <label class="flex flex-col gap-1 text-xs text-muted-foreground">
          {{ t('club.period.to') }}
          <input
            v-model="club.customTo"
            type="date"
            class="h-11 rounded-xl border border-border bg-background px-3 text-base text-foreground [color-scheme:dark]"
          />
        </label>
      </div>
      <div class="flex flex-col gap-1">
        <span class="text-xs text-muted-foreground">{{ t('club.minGames.hint') }}</span>
        <SegmentedControl
          v-model="club.minGames"
          :options="MIN_GAMES"
          :label="t('club.minGames.label')"
        />
      </div>
    </BaseCard>

    <StateView
      :is-loading="club.isLoading && !club.stats"
      :error="club.stats ? null : club.error"
      :is-empty="empty"
      :empty-text="t('club.empty')"
      @retry="club.load"
    >
      <div
        v-if="club.stats"
        class="flex flex-col gap-8 md:gap-10"
        :class="club.isLoading ? 'opacity-60' : undefined"
      >
        <nav
          :aria-label="t('club.sections.label')"
          class="sticky top-0 z-10 -mx-4 flex gap-1.5 overflow-x-auto bg-background/80 px-4 py-2 backdrop-blur md:mx-0 md:rounded-xl md:px-2"
        >
          <button
            v-for="s in SECTIONS"
            :key="s.id"
            type="button"
            class="min-h-11 shrink-0 rounded-full border border-border bg-secondary px-4 text-sm font-semibold text-muted-foreground transition-colors hover:text-foreground"
            @click="jump(s.id)"
          >
            {{ s.label }}
          </button>
        </nav>

        <section aria-labelledby="overview" class="flex scroll-mt-16 flex-col gap-4">
          <p class="font-mono text-xs tracking-[0.2em] text-gold uppercase">
            {{ day(club.stats.period.from) }} — {{ day(club.stats.period.to) }} ·
            {{ t('club.evenings', club.stats.overview.evenings) }}
          </p>
          <SectionTitle
            id="overview"
            suit="♠"
            :title="t('club.overview.title')"
            :hint="t('club.overview.hint', { currency: club.currency })"
          />
          <ClubOverview :stats="club.stats" />
        </section>

        <section aria-labelledby="rating" class="flex scroll-mt-16 flex-col gap-4">
          <SectionTitle
            id="rating"
            suit="♥"
            :title="t('club.rating.title')"
            :hint="`${t('club.rating.hint')} ${sampleNote}`"
          />
          <p v-if="club.players.length === 0" class="text-sm text-muted-foreground">
            {{ t('club.rating.none') }}
          </p>
          <ClubRating
            v-else
            :players="club.players"
            :currency="club.currency"
            :my-id="auth.user?.telegram_id ?? null"
            @select="selected = $event"
          />
        </section>

        <section
          v-if="club.players.length"
          aria-labelledby="pnl"
          class="flex scroll-mt-16 flex-col gap-4"
        >
          <SectionTitle id="pnl" suit="♦" :title="t('club.pnl.title')" :hint="t('club.pnl.hint')" />
          <PnlChart
            :players="club.players"
            :currency="club.currency"
            :selected-id="selected?.user_id ?? null"
            @select="selected = $event"
          />
        </section>

        <section
          v-if="club.players.length"
          aria-labelledby="tops"
          class="flex scroll-mt-16 flex-col gap-4"
        >
          <SectionTitle id="tops" suit="♣" :title="t('club.tops.title')" :hint="sampleNote" />
          <ClubTops :players="club.players" :currency="club.currency" @select="selected = $event" />
        </section>

        <section aria-labelledby="records" class="flex scroll-mt-16 flex-col gap-4">
          <SectionTitle
            id="records"
            suit="♠"
            :title="t('club.records.title')"
            :hint="t('club.records.hint')"
          />
          <ClubRecords :stats="club.stats" />
        </section>

        <section aria-labelledby="activity" class="flex scroll-mt-16 flex-col gap-4">
          <SectionTitle
            id="activity"
            suit="♥"
            :title="t('club.activity.title')"
            :hint="t('club.activity.hint')"
          />
          <ClubActivity :stats="club.stats" />
        </section>
      </div>
    </StateView>

    <ClubPlayerSheet
      :player="selected"
      :currency="club.currency"
      :rank="rank"
      @close="selected = null"
    />
  </div>
</template>
