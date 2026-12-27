<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import SegmentedControl from '@/components/SegmentedControl.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import type { ClubStats, Streak } from '@/types/club'
import {
  formatChips,
  formatDate,
  formatMoney,
  formatPercent,
  formatSignedMoney,
} from '@/utils/format'

const props = defineProps<{ stats: ClubStats }>()
const { t } = useI18n()

/** Как в статистике клуба: ROI на меньшей выборке — лотерея одного вечера. */
const ROI_MIN_GAMES = 15

const r = computed(() => props.stats.records)
const c = computed(() => props.stats.currency)
const day = (iso: string): string => formatDate(`${iso}T12:00:00`)

const mostActive = computed(
  () =>
    [...props.stats.players].sort((a, b) => b.games - a.games || b.buyin_count - a.buyin_count)[0],
)
const bestRoi = computed(
  () =>
    props.stats.players.filter((p) => p.games >= ROI_MIN_GAMES).sort((a, b) => b.roi - a.roi)[0],
)

function streakText(list: Streak[]): string {
  if (list.length === 0) return t('common.noValue')
  const [first, ...rest] = list
  const same = rest.filter((s) => s.length === first.length).map((s) => s.name)
  const next = rest.find((s) => s.length < first.length)
  const head = [first.name, ...same].join(t('club.records.and'))
  return next ? t('club.records.streakNext', { head, name: next.name, length: next.length }) : head
}

const cards = computed(() => {
  const win = r.value.top_win_evenings[0]
  const loss = r.value.top_loss_evenings[0]
  const q = r.value.biggest_quit
  const bank = r.value.biggest_bank
  const most = r.value.most_players
  return [
    win && {
      title: t('club.records.biggestWin'),
      value: formatSignedMoney(win.pl, c.value),
      note: `${win.name}, ${day(win.date)}`,
    },
    loss && {
      title: t('club.records.biggestLoss'),
      value: formatSignedMoney(loss.pl, c.value),
      note: `${loss.name}, ${day(loss.date)}`,
    },
    q && {
      title: t('club.records.biggestQuit'),
      value: formatMoney(q.amount, c.value),
      note: `${q.name}, ${day(q.date)}${q.chips ? `: ${t('club.records.chips', { chips: formatChips(q.chips) }, q.chips)}` : ''}`,
    },
    bank && {
      title: t('club.records.biggestBank'),
      value: formatMoney(bank.amount, c.value),
      note: `${day(bank.date)}, ${t('club.records.players', bank.players)}`,
    },
    most && {
      title: t('club.records.mostPlayers'),
      value: String(most.players),
      note: day(most.date),
    },
    mostActive.value && {
      title: t('club.records.mostActive'),
      value: t('club.games', mostActive.value.games),
      note: `${mostActive.value.name}: ${t(
        'club.records.operations',
        { ops: formatChips(mostActive.value.buyin_count + mostActive.value.quit_count) },
        mostActive.value.buyin_count + mostActive.value.quit_count,
      )}`,
    },
    bestRoi.value && {
      title: t('club.records.bestRoi', { min: ROI_MIN_GAMES }),
      value: formatPercent(bestRoi.value.roi),
      note: `${bestRoi.value.name}, ${t('club.games', bestRoi.value.games)}, ${formatSignedMoney(bestRoi.value.pl, c.value)}`,
    },
    r.value.win_streaks[0] && {
      title: t('club.records.winStreak'),
      value: String(r.value.win_streaks[0].length),
      note: streakText(r.value.win_streaks),
    },
    r.value.loss_streaks[0] && {
      title: t('club.records.lossStreak'),
      value: String(r.value.loss_streaks[0].length),
      note: streakText(r.value.loss_streaks),
    },
  ].filter((x): x is { title: string; value: string; note: string } => Boolean(x))
})

const side = ref<'win' | 'loss'>('win')
const evenings = computed(() =>
  side.value === 'win'
    ? r.value.top_win_evenings.filter((e) => e.pl > 0)
    : r.value.top_loss_evenings.filter((e) => e.pl < 0),
)
</script>

<template>
  <div class="flex flex-col gap-4">
    <div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
      <div
        v-for="card in cards"
        :key="card.title"
        class="rounded-xl border border-border bg-card/90 p-4 backdrop-blur-sm"
      >
        <p class="text-xs font-semibold tracking-wider text-gold uppercase">{{ card.title }}</p>
        <p class="mt-2 text-2xl leading-none font-extrabold tabular-nums">{{ card.value }}</p>
        <p class="mt-2 text-sm text-pretty text-muted-foreground">{{ card.note }}</p>
      </div>
    </div>

    <BaseCard>
      <SegmentedControl
        v-model="side"
        :options="[
          { value: 'win', label: t('club.records.topWins') },
          { value: 'loss', label: t('club.records.topLosses') },
        ]"
        :label="t('club.records.eveningsLabel')"
      />
      <p v-if="evenings.length === 0" class="mt-3 text-sm text-muted-foreground">
        {{ t('club.records.noEvenings') }}
      </p>
      <ol v-else class="mt-3 flex flex-col gap-1">
        <li
          v-for="(e, index) in evenings"
          :key="`${e.user_id}-${e.date}`"
          class="flex items-baseline gap-2 rounded-lg px-1 py-1.5"
        >
          <span class="w-5 shrink-0 text-right text-xs text-muted-foreground tabular-nums">{{
            index + 1
          }}</span>
          <span class="min-w-0 flex-1 truncate">
            {{ e.name }} <span class="text-sm text-muted-foreground">{{ day(e.date) }}</span>
          </span>
          <span
            class="shrink-0 font-semibold tabular-nums"
            :class="e.pl > 0 ? 'text-primary' : 'text-destructive'"
          >
            {{ formatSignedMoney(e.pl, c) }}
          </span>
        </li>
      </ol>
    </BaseCard>
  </div>
</template>
