<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ArrowDown, ArrowUp, Search } from 'lucide-vue-next'
import { useI18n } from 'vue-i18n'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import SegmentedControl from '@/components/SegmentedControl.vue'
import StateView from '@/components/StateView.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import MyStatsPanel from '@/components/stats/MyStatsPanel.vue'
import PlayerSheet from '@/components/stats/PlayerSheet.vue'
import { useAuthStore } from '@/stores/auth'
import { useGameStore } from '@/stores/game'
import { useMyStatsStore } from '@/stores/myStats'
import {
  MIN_GAMES,
  useStatsStore,
  type PeriodPreset,
  type PlayerRow,
  type SortField,
  type StatsView,
} from '@/stores/stats'
import {
  formatAverage,
  formatMoney,
  formatPercent,
  formatSignedMoney,
  toneOf,
} from '@/utils/format'

const stats = useStatsStore()
const auth = useAuthStore()
const gameStore = useGameStore()
const my = useMyStatsStore()
const { t } = useI18n()

const VIEWS = computed<{ value: StatsView; label: string }[]>(() => [
  { value: 'players', label: t('stats.views.players') },
  { value: 'me', label: t('stats.views.me') },
])

function loadView(force = false): void {
  if (stats.view === 'players') void stats.load(force)
  else if (auth.user) void my.load(auth.user.telegram_id, force)
}

watch(
  () => stats.view,
  () => loadView(),
  { immediate: true },
)

// Валюту знает только конфиг игры; статистика её не отдаёт
const currency = computed(() => gameStore.rules?.currency ?? 'EUR')
const myId = computed(() => auth.user?.telegram_id ?? null)
const selected = ref<PlayerRow | null>(null)

const PERIODS = computed<{ value: PeriodPreset; label: string }[]>(() => [
  { value: 'year', label: t('stats.periods.year') },
  { value: 'all', label: t('stats.periods.all') },
  { value: 'custom', label: t('stats.periods.custom') },
])
const MOBILE_SORTS = computed<{ value: SortField; label: string }[]>(() => [
  { value: 'roi', label: t('stats.columns.roi') },
  { value: 'profit', label: t('stats.columns.profit') },
  { value: 'gamesPlayed', label: t('stats.columns.games') },
])
const COLUMNS = computed<{ field: SortField; label: string; title?: string }[]>(() => [
  { field: 'name', label: t('stats.columns.player') },
  { field: 'gamesPlayed', label: t('stats.columns.games') },
  { field: 'totalBuyin', label: t('stats.columns.buyins'), title: t('stats.columns.buyinsTitle') },
  {
    field: 'avgBuyinsPerGame',
    label: t('stats.columns.avgBuyins'),
    title: t('stats.columns.avgBuyinsTitle'),
  },
  { field: 'profit', label: t('stats.columns.profit') },
  { field: 'roi', label: t('stats.columns.roi'), title: t('stats.columns.roiTitle') },
])
const TONE = {
  primary: 'text-primary',
  destructive: 'text-destructive',
  default: 'text-foreground',
}

const mobileSort = computed<SortField>({
  get: () =>
    MOBILE_SORTS.value.some((s) => s.value === stats.sortField) ? stats.sortField : 'roi',
  set: (field) => {
    stats.sortField = field
    stats.sortAsc = false
  },
})

function ariaSort(field: SortField): 'ascending' | 'descending' | undefined {
  if (stats.sortField !== field) return undefined
  return stats.sortAsc ? 'ascending' : 'descending'
}
</script>

<template>
  <div class="flex flex-col gap-4 md:gap-6">
    <SegmentedControl v-model="stats.view" :options="VIEWS" :label="t('stats.views.label')" />
    <BaseCard class="flex flex-col gap-3">
      <SegmentedControl
        v-model="stats.preset"
        :options="PERIODS"
        :label="t('stats.periods.label')"
      />
      <div v-if="stats.preset === 'custom'" class="grid grid-cols-2 gap-2">
        <label class="flex flex-col gap-1 text-xs text-muted-foreground">
          {{ t('stats.from') }}
          <input
            v-model="stats.customFrom"
            type="date"
            :min="stats.firstDay ?? undefined"
            class="h-11 rounded-xl border border-border bg-background px-3 text-base text-foreground [color-scheme:dark]"
          />
        </label>
        <label class="flex flex-col gap-1 text-xs text-muted-foreground">
          {{ t('stats.to') }}
          <input
            v-model="stats.customTo"
            type="date"
            class="h-11 rounded-xl border border-border bg-background px-3 text-base text-foreground [color-scheme:dark]"
          />
        </label>
      </div>
      <div v-if="stats.view === 'players'" class="flex flex-col gap-3 sm:flex-row sm:items-center">
        <label class="relative flex-1">
          <span class="sr-only">{{ t('stats.searchLabel') }}</span>
          <Search
            class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden="true"
          />
          <input
            v-model="stats.search"
            type="search"
            :placeholder="t('stats.searchPlaceholder')"
            class="h-11 w-full rounded-xl border border-border bg-background pr-3 pl-9 text-base"
          />
        </label>
        <label class="flex min-h-11 items-center gap-2 text-sm">
          <input
            v-model="stats.hideSmallSample"
            type="checkbox"
            class="size-5 rounded accent-primary"
          />
          {{ t('stats.minGames', { n: MIN_GAMES }) }}
        </label>
      </div>
    </BaseCard>

    <StateView
      v-if="stats.view === 'me'"
      :is-loading="my.isLoading && !my.loaded"
      :error="my.error"
      :is-empty="false"
      @retry="loadView(true)"
    >
      <MyStatsPanel :currency="currency" />
    </StateView>

    <StateView
      v-else
      :is-loading="stats.isLoading && !stats.loaded"
      :error="stats.error"
      :is-empty="stats.loaded && stats.rows.length === 0"
      :empty-text="t('stats.empty')"
      @retry="loadView(true)"
    >
      <!-- Мобильный: список строк, сортировка сегментами -->
      <BaseCard class="md:hidden">
        <SegmentedControl
          v-model="mobileSort"
          :options="MOBILE_SORTS"
          :label="t('stats.sortLabel')"
        />
        <ol class="mt-3 flex flex-col gap-2">
          <li v-for="(row, index) in stats.rows" :key="row.userId">
            <button
              type="button"
              class="flex w-full items-center gap-3 rounded-xl bg-secondary px-3 py-2.5 text-left transition-colors hover:bg-card"
              :class="row.userId === myId ? 'ring-1 ring-primary/40' : undefined"
              @click="selected = row"
            >
              <span
                class="w-5 shrink-0 text-center text-sm font-bold tabular-nums"
                :class="index === 0 ? 'text-gold' : 'text-muted-foreground'"
              >
                {{ index + 1 }}
              </span>
              <PlayerAvatar
                :name="row.name"
                :photo-url="null"
                :player-id="String(row.userId)"
                :size="36"
              />
              <span class="min-w-0 flex-1">
                <span class="block truncate font-semibold">{{ row.name }}</span>
                <span class="block text-xs text-muted-foreground tabular-nums">
                  {{ t('stats.gamesCount', row.stats.gamesPlayed) }} ·
                  {{
                    t('stats.rowBuyins', { amount: formatMoney(row.stats.totalBuyin, currency) })
                  }}
                </span>
              </span>
              <span class="shrink-0 text-right tabular-nums">
                <span class="block font-bold" :class="TONE[toneOf(row.stats.profit)]">
                  {{ formatSignedMoney(row.stats.profit, currency) }}
                </span>
                <span class="block text-xs text-muted-foreground">
                  ROI {{ formatPercent(row.stats.roi) }}
                </span>
              </span>
            </button>
          </li>
        </ol>
      </BaseCard>

      <!-- md+: таблица с сортировкой по столбцам -->
      <BaseCard flush class="hidden overflow-x-auto md:block">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-border">
              <th
                scope="col"
                class="px-4 py-3 text-left text-xs tracking-wide text-muted-foreground uppercase"
              >
                #
              </th>
              <th
                v-for="column in COLUMNS"
                :key="column.field"
                scope="col"
                :aria-sort="ariaSort(column.field)"
                class="px-4 py-3 text-xs tracking-wide text-muted-foreground uppercase"
                :class="column.field === 'name' ? 'text-left' : 'text-right'"
              >
                <button
                  type="button"
                  :title="column.title"
                  class="inline-flex min-h-11 items-center gap-1 uppercase hover:text-foreground"
                  @click="stats.setSort(column.field)"
                >
                  {{ column.label }}
                  <ArrowUp
                    v-if="stats.sortField === column.field && stats.sortAsc"
                    class="size-3.5"
                    aria-hidden="true"
                  />
                  <ArrowDown
                    v-else-if="stats.sortField === column.field"
                    class="size-3.5"
                    aria-hidden="true"
                  />
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, index) in stats.rows"
              :key="row.userId"
              class="border-b border-border last:border-b-0"
              :class="row.userId === myId ? 'bg-primary/5' : undefined"
            >
              <td
                class="px-4 py-2 font-bold tabular-nums"
                :class="index === 0 ? 'text-gold' : 'text-muted-foreground'"
              >
                {{ index + 1 }}
              </td>
              <td class="px-4 py-2">
                <button
                  type="button"
                  class="flex min-h-11 items-center gap-3 text-left font-semibold hover:text-primary"
                  @click="selected = row"
                >
                  <PlayerAvatar
                    :name="row.name"
                    :photo-url="null"
                    :player-id="String(row.userId)"
                    :size="32"
                  />
                  {{ row.name }}
                </button>
              </td>
              <td class="px-4 py-2 text-right tabular-nums">{{ row.stats.gamesPlayed }}</td>
              <td class="px-4 py-2 text-right tabular-nums">
                {{ formatMoney(row.stats.totalBuyin, currency) }}
              </td>
              <td class="px-4 py-2 text-right tabular-nums">
                {{ formatAverage(row.stats.avgBuyinsPerGame) }}
              </td>
              <td
                class="px-4 py-2 text-right font-bold tabular-nums"
                :class="TONE[toneOf(row.stats.profit)]"
              >
                {{ formatSignedMoney(row.stats.profit, currency) }}
              </td>
              <td
                class="px-4 py-2 text-right font-bold tabular-nums"
                :class="TONE[toneOf(row.stats.roi)]"
              >
                {{ formatPercent(row.stats.roi) }}
              </td>
            </tr>
          </tbody>
        </table>
      </BaseCard>
    </StateView>

    <PlayerSheet
      :player="selected"
      :period="stats.period"
      :currency="currency"
      @close="selected = null"
    />
  </div>
</template>
