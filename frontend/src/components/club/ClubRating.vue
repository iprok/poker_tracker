<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowDown, ArrowUp } from 'lucide-vue-next'
import SegmentedControl from '@/components/SegmentedControl.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import { LOCALE_TAGS, currentLocale } from '@/i18n'
import type { ClubPlayer } from '@/types/club'
import { formatMoney, formatPercent, formatSignedMoney, toneOf } from '@/utils/format'

const props = defineProps<{ players: ClubPlayer[]; currency: string; myId: number | null }>()
const emit = defineEmits<{ select: [player: ClubPlayer] }>()
const { t } = useI18n()

type Field =
  'pl' | 'roi' | 'games' | 'buyin_count' | 'buyin_sum' | 'quit_sum' | 'win_rate' | 'buyin_per_game'
const field = ref<Field>('pl')
/** На телефоне полный список из десятков строк — это несколько экранов прокрутки. */
const MOBILE_LIMIT = 10
const expanded = ref(false)
const asc = ref(false)

const COLUMNS = computed<{ field: Field; label: string; title?: string }[]>(() => [
  { field: 'games', label: t('club.rating.columns.games') },
  { field: 'buyin_count', label: t('club.rating.columns.buyinCount') },
  { field: 'buyin_sum', label: t('club.rating.columns.buyinSum') },
  { field: 'quit_sum', label: t('club.rating.columns.quitSum') },
  { field: 'pl', label: 'P/L', title: t('club.rating.columns.plTitle') },
  { field: 'roi', label: 'ROI', title: t('club.rating.columns.roiTitle') },
  {
    field: 'win_rate',
    label: t('club.rating.columns.winRate'),
    title: t('club.rating.columns.winRateTitle'),
  },
  { field: 'buyin_per_game', label: t('club.rating.columns.buyinPerGame') },
])
const MOBILE = computed<{ value: Field; label: string }[]>(() => [
  { value: 'pl', label: 'P/L' },
  { value: 'roi', label: 'ROI' },
  { value: 'games', label: t('club.rating.columns.gamesShort') },
])
const TONE = {
  primary: 'text-primary',
  destructive: 'text-destructive',
  default: 'text-foreground',
}

const rows = computed(() => {
  const dir = asc.value ? 1 : -1
  return [...props.players].sort(
    (a, b) =>
      dir * (a[field.value] - b[field.value]) ||
      a.name.localeCompare(b.name, LOCALE_TAGS[currentLocale()]),
  )
})

const mobileField = computed<Field>({
  get: () => (MOBILE.value.some((m) => m.value === field.value) ? field.value : 'pl'),
  set: (value) => {
    field.value = value
    asc.value = false
  },
})

function sortBy(next: Field): void {
  if (field.value === next) asc.value = !asc.value
  else {
    field.value = next
    asc.value = false
  }
}

function cell(p: ClubPlayer, f: Field): string {
  switch (f) {
    case 'buyin_sum':
    case 'quit_sum':
    case 'buyin_per_game':
      return formatMoney(p[f], props.currency)
    case 'pl':
      return formatSignedMoney(p.pl, props.currency)
    case 'roi':
    case 'win_rate':
      return formatPercent(p[f])
    default:
      return String(p[f])
  }
}
</script>

<template>
  <BaseCard class="md:hidden">
    <SegmentedControl v-model="mobileField" :options="MOBILE" :label="t('club.rating.sortLabel')" />
    <ol class="mt-3 flex flex-col gap-2">
      <li v-for="(p, index) in expanded ? rows : rows.slice(0, MOBILE_LIMIT)" :key="p.user_id">
        <button
          type="button"
          class="flex w-full items-center gap-3 rounded-xl bg-secondary px-3 py-2.5 text-left transition-colors hover:bg-card"
          :class="p.user_id === myId ? 'ring-1 ring-primary/40' : undefined"
          @click="emit('select', p)"
        >
          <span
            class="w-6 shrink-0 text-center text-sm font-bold text-muted-foreground tabular-nums"
          >
            {{ index + 1 }}
          </span>
          <span class="min-w-0 flex-1">
            <span class="block truncate font-semibold">{{ p.name }}</span>
            <span class="block text-xs text-muted-foreground tabular-nums">
              {{ t('club.games', p.games) }} ·
              {{ t('club.rating.inPlus', { rate: formatPercent(p.win_rate) }) }}
            </span>
          </span>
          <span class="shrink-0 text-right tabular-nums">
            <span class="block font-bold" :class="TONE[toneOf(p.pl)]">{{ cell(p, 'pl') }}</span>
            <span class="block text-xs" :class="TONE[toneOf(p.roi)]">ROI {{ cell(p, 'roi') }}</span>
          </span>
        </button>
      </li>
    </ol>
    <button
      v-if="rows.length > MOBILE_LIMIT"
      type="button"
      class="mt-3 min-h-11 w-full rounded-xl border border-border px-4 text-sm font-semibold text-muted-foreground transition-colors hover:text-foreground"
      @click="expanded = !expanded"
    >
      {{ expanded ? t('club.rating.collapse') : t('club.rating.showAll', { n: rows.length }) }}
    </button>
  </BaseCard>

  <BaseCard flush class="hidden overflow-x-auto md:block">
    <table class="w-full text-sm">
      <thead>
        <tr class="border-b border-border text-xs tracking-wide text-muted-foreground uppercase">
          <th scope="col" class="px-3 py-2 text-left">#</th>
          <th scope="col" class="px-3 py-2 text-left">{{ t('club.player') }}</th>
          <th
            v-for="col in COLUMNS"
            :key="col.field"
            scope="col"
            class="px-3 py-2 text-right"
            :aria-sort="field === col.field ? (asc ? 'ascending' : 'descending') : undefined"
          >
            <button
              type="button"
              :title="col.title"
              class="inline-flex min-h-11 items-center gap-1 uppercase hover:text-foreground"
              :class="field === col.field ? 'text-gold' : undefined"
              @click="sortBy(col.field)"
            >
              {{ col.label }}
              <ArrowUp v-if="field === col.field && asc" class="size-3.5" aria-hidden="true" />
              <ArrowDown v-else-if="field === col.field" class="size-3.5" aria-hidden="true" />
            </button>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="(p, index) in rows"
          :key="p.user_id"
          class="cursor-pointer border-b border-border transition-colors last:border-b-0 hover:bg-secondary"
          :class="p.user_id === myId ? 'bg-primary/5' : undefined"
          @click="emit('select', p)"
        >
          <td class="px-3 py-2.5 text-muted-foreground tabular-nums">{{ index + 1 }}</td>
          <td class="px-3 py-2.5 font-semibold whitespace-nowrap">
            <button
              type="button"
              class="text-left hover:text-primary"
              @click.stop="emit('select', p)"
            >
              {{ p.name }}
            </button>
          </td>
          <td
            v-for="col in COLUMNS"
            :key="col.field"
            class="px-3 py-2.5 text-right whitespace-nowrap tabular-nums"
            :class="
              col.field === 'pl' || col.field === 'roi' ? TONE[toneOf(p[col.field])] : undefined
            "
          >
            {{ cell(p, col.field) }}
          </td>
        </tr>
      </tbody>
    </table>
  </BaseCard>
</template>
