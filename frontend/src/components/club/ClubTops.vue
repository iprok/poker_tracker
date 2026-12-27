<script setup lang="ts">
import { computed, ref } from 'vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import type { ClubPlayer } from '@/types/club'
import { barShare, buildTops, type TopKey } from '@/utils/club'

const props = defineProps<{ players: ClubPlayer[]; currency: string }>()
const emit = defineEmits<{ select: [player: ClubPlayer] }>()

const tops = computed(() => buildTops(props.players, props.currency))
const active = ref<TopKey>('profit')
const BAR = { primary: 'bg-primary', destructive: 'bg-destructive', gold: 'bg-gold' }
const VALUE = { primary: 'text-primary', destructive: 'text-destructive', gold: 'text-foreground' }
</script>

<template>
  <div class="flex flex-col gap-3">
    <!-- На мобильном по одному списку: шесть таблиц подряд — это длинная лента -->
    <div
      class="-mx-1 flex gap-1.5 overflow-x-auto px-1 pb-1 md:hidden"
      role="tablist"
      :aria-label="$t('club.sections.tops')"
    >
      <button
        v-for="top in tops"
        :key="top.key"
        type="button"
        role="tab"
        :aria-selected="active === top.key"
        class="min-h-11 shrink-0 rounded-full border px-4 text-sm font-semibold transition-colors"
        :class="
          active === top.key
            ? 'border-gold bg-gold/15 text-gold'
            : 'border-border bg-secondary text-muted-foreground hover:text-foreground'
        "
        @click="active = top.key"
      >
        {{ top.short }}
      </button>
    </div>
    <div class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <BaseCard
        v-for="top in tops"
        :key="top.key"
        :class="active === top.key ? undefined : 'hidden md:block'"
      >
        <CardTitle>{{ top.title }}</CardTitle>
        <p v-if="top.rows.length === 0" class="text-sm text-muted-foreground">
          {{ $t('club.tops.empty') }}
        </p>
        <ol v-else class="flex flex-col gap-1">
          <li v-for="(row, index) in top.rows" :key="row.player.user_id">
            <button
              type="button"
              class="w-full rounded-lg px-1 py-1.5 text-left transition-colors hover:bg-secondary"
              @click="emit('select', row.player)"
            >
              <span class="flex items-baseline gap-2">
                <span class="w-5 shrink-0 text-right text-xs text-muted-foreground tabular-nums">{{
                  index + 1
                }}</span>
                <span class="min-w-0 flex-1 truncate">{{ row.player.name }}</span>
                <span class="shrink-0 font-semibold tabular-nums" :class="VALUE[top.tone]">{{
                  row.label
                }}</span>
                <span v-if="row.hint" class="shrink-0 text-xs text-muted-foreground tabular-nums"
                  >({{ row.hint }})</span
                >
              </span>
              <span class="mt-1 ml-7 block h-1.5 rounded-full bg-secondary" aria-hidden="true">
                <span
                  class="block h-full rounded-full"
                  :class="BAR[top.tone]"
                  :style="{ width: `${barShare(row.value, top.rows[0].value)}%` }"
                />
              </span>
            </button>
          </li>
        </ol>
      </BaseCard>
    </div>
  </div>
</template>
