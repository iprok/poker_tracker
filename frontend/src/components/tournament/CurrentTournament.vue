<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Crown, UserX, X } from 'lucide-vue-next'
import BottomSheetConfirm from '@/components/BottomSheetConfirm.vue'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import StateView from '@/components/StateView.vue'
import TournamentStatusPill from '@/components/TournamentStatusPill.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import { useNow } from '@/composables/useNow'
import { usePolling } from '@/composables/usePolling'
import { ApiError } from '@/services/http'
import type { TournamentTarget } from '@/services/tournamentControlService'
import { useToastStore } from '@/stores/toast'
import { useTournamentStore, type TournamentAction } from '@/stores/tournament'
import type { TournamentParticipant } from '@/types/api'
import { errorText } from '@/utils/errorMessages'
import { formatDuration, parseServerDate } from '@/utils/format'
import { eliminated, participantName, seating } from '@/utils/tournament'

// Регистрируются и выбывают с разных телефонов и через бота
const POLL_MS = 10000

const emit = defineEmits<{ changed: [] }>()
const store = useTournamentStore()
const toast = useToastStore()
const now = useNow()
const { t } = useI18n()

onMounted(() => void store.refresh())
usePolling(() => store.refresh(), POLL_MS)

interface Confirm {
  action: TournamentAction
  title: string
  text?: string
  confirmLabel: string
  danger?: boolean
  telegramId?: number
}
const confirm = ref<Confirm | null>(null)
/** Турнир и стадия на момент открытия подтверждения. */
let expected: TournamentTarget | null = null
const confirmError = ref<string | undefined>(undefined)

const isAdmin = computed(() => store.me?.is_admin ?? false)
const canAct = computed(() => store.me?.can_act ?? false)
const tables = computed(() => seating(store.participants))
const out = computed(() => eliminated(store.participants))
/** Место, которое займёт следующий выбывший: в игре осталось ровно столько игроков. */
const nextRank = computed(() => store.inGame.length)
const elapsed = computed(() => {
  const start = store.tournament?.start_time
  return start ? (now.value - parseServerDate(start).getTime()) / 1000 : 0
})
const amLast = computed(() => store.myEntry?.status === 'Active' && store.inGame.length === 1)

function ask(next: Confirm): void {
  confirmError.value = undefined
  expected = store.target
  confirm.value = next
}

function close(): void {
  if (!store.pending) confirm.value = null
}

async function submit(): Promise<void> {
  const current = confirm.value
  if (!current) return
  confirmError.value = undefined
  try {
    await store.run(current.action, expected, current.telegramId)
    confirm.value = null
    toast.show(t(`tournament.done.${current.action}`))
    emit('changed')
  } catch (e) {
    void store.refresh()
    if (e instanceof ApiError && e.code === 'tournament_changed') {
      // Подтверждение было для другой стадии или турнира: игрок увидит новый экран и решит заново
      confirm.value = null
      toast.show(errorText(e))
      return
    }
    confirmError.value = errorText(e)
  }
}

function askKick(p: TournamentParticipant): void {
  if (p.telegram_id === null) return
  const name = participantName(p)
  ask(
    store.registrationOpen
      ? {
          action: 'kick',
          telegramId: p.telegram_id,
          title: t('tournament.confirmRemove.title', { name }),
          text: t('tournament.confirmRemove.text'),
          confirmLabel: t('tournament.confirmRemove.confirm'),
          danger: true,
        }
      : {
          action: 'kick',
          telegramId: p.telegram_id,
          title:
            nextRank.value === 1
              ? t('tournament.confirmKick.winnerTitle', { name })
              : t('tournament.confirmKick.bustTitle', { name }),
          text: t('tournament.confirmKick.text', { rank: nextRank.value }),
          confirmLabel:
            nextRank.value === 1
              ? t('tournament.recordWin')
              : t('tournament.confirmKick.knockedOut'),
          danger: nextRank.value !== 1,
        },
  )
}

function askLeave(): void {
  if (store.registrationOpen) {
    ask({
      action: 'leave',
      title: t('tournament.confirmCancel.title'),
      text: t('tournament.confirmCancel.text'),
      confirmLabel: t('tournament.cancelRegistration'),
      danger: true,
    })
  } else if (amLast.value) {
    ask({
      action: 'leave',
      title: t('tournament.confirmWin.title'),
      text: t('tournament.confirmWin.text'),
      confirmLabel: t('tournament.recordWin'),
    })
  } else {
    ask({
      action: 'leave',
      title: t('tournament.confirmBust.title'),
      text: t('tournament.confirmBust.text', { rank: nextRank.value }),
      confirmLabel: t('tournament.bustOut'),
      danger: true,
    })
  }
}

const shuffleText = computed(() => t('tournament.confirmShuffle.text', store.participants.length))
</script>

<template>
  <StateView
    :is-loading="store.isLoading && !store.state"
    :error="store.state ? null : store.error"
    :is-empty="false"
    @retry="store.refresh"
  >
    <template v-if="store.state">
      <p
        v-if="!canAct"
        role="note"
        class="mb-4 rounded-xl border border-gold/40 bg-gold/10 p-3 text-center text-sm text-gold"
      >
        {{ t('tournament.notMember') }}
      </p>

      <!-- Турнира нет -->
      <BaseCard v-if="!store.tournament" class="flex flex-col items-center gap-4 py-10 text-center">
        <Crown class="size-12 text-gold" aria-hidden="true" />
        <div>
          <h2 class="text-xl font-bold text-balance">{{ t('tournament.none.title') }}</h2>
          <p class="mt-1 text-sm text-pretty text-muted-foreground">
            {{ isAdmin ? t('tournament.none.adminHint') : t('tournament.none.playerHint') }}
          </p>
        </div>
        <button
          v-if="isAdmin"
          type="button"
          data-testid="tournament-start"
          class="h-14 w-full max-w-xs rounded-xl bg-primary px-6 font-semibold text-primary-foreground shadow-lg shadow-primary/20 transition-colors hover:bg-primary/90 disabled:opacity-50"
          :disabled="!canAct"
          @click="
            ask({
              action: 'start',
              title: t('tournament.confirmStart.title'),
              text: t('tournament.confirmStart.text'),
              confirmLabel: t('tournament.openRegistration'),
            })
          "
        >
          {{ t('tournament.openRegistration') }}
        </button>
      </BaseCard>

      <div v-else class="flex flex-col gap-4 md:gap-6">
        <BaseCard>
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <div class="flex items-center gap-2">
                <h2 class="text-xl font-bold whitespace-nowrap sm:text-2xl">
                  {{ t('tournament.title', { id: store.tournament.id }) }}
                </h2>
                <TournamentStatusPill :status="store.tournament.status" />
              </div>
              <p class="mt-1 text-sm text-muted-foreground tabular-nums">
                <template v-if="store.registrationOpen">
                  {{ t('tournament.registered', { n: store.participants.length }) }}
                </template>
                <template v-else>
                  {{
                    t('tournament.inGameOf', {
                      inGame: store.inGame.length,
                      total: store.participants.length,
                    })
                  }}
                </template>
              </p>
            </div>
            <div v-if="store.running" class="shrink-0 text-right">
              <p class="text-xs text-muted-foreground">{{ t('tournament.running') }}</p>
              <p class="text-xl font-bold whitespace-nowrap tabular-nums sm:text-2xl">
                {{ formatDuration(elapsed) }}
              </p>
            </div>
          </div>

          <!-- Моё участие -->
          <div class="mt-4 rounded-xl bg-secondary p-3">
            <p v-if="!store.myEntry" class="text-sm text-muted-foreground">
              {{
                store.registrationOpen
                  ? t('tournament.me.notRegistered')
                  : t('tournament.me.notPlaying')
              }}
            </p>
            <p v-else-if="store.myEntry.status === 'Registered'" class="text-sm">
              {{ t('tournament.me.registered') }}
            </p>
            <p v-else-if="store.myEntry.status === 'Active'" class="text-sm">
              <template v-if="store.myEntry.table_number">
                {{
                  t('tournament.me.seat', {
                    table: store.myEntry.table_number,
                    seat: store.myEntry.position_number ?? t('common.noValue'),
                  })
                }}
              </template>
              <template v-else>{{ t('tournament.me.inGame') }}</template>
            </p>
            <p v-else class="text-sm">
              <b class="text-gold">{{
                t('tournament.me.finished', { rank: store.myEntry.rank ?? 0 })
              }}</b>
            </p>

            <button
              v-if="store.registrationOpen && !store.myEntry"
              type="button"
              data-testid="tournament-join"
              class="mt-3 h-14 w-full rounded-xl bg-primary px-4 font-semibold text-primary-foreground shadow-lg shadow-primary/20 transition-colors hover:bg-primary/90 disabled:opacity-50"
              :disabled="!canAct"
              @click="
                ask({
                  action: 'join',
                  title: t('tournament.confirmJoin.title'),
                  confirmLabel: t('tournament.confirmJoin.confirm'),
                })
              "
            >
              {{ t('tournament.join') }}
            </button>
            <button
              v-else-if="store.myEntry?.status === 'Registered'"
              type="button"
              class="mt-3 min-h-12 w-full rounded-xl border border-border bg-background px-4 font-semibold text-destructive transition-colors hover:bg-card disabled:opacity-50"
              :disabled="!canAct"
              @click="askLeave"
            >
              {{ t('tournament.cancelRegistration') }}
            </button>
            <button
              v-else-if="store.myEntry?.status === 'Active'"
              type="button"
              data-testid="tournament-leave"
              class="mt-3 h-14 w-full rounded-xl px-4 font-semibold transition-colors disabled:opacity-50"
              :class="
                amLast
                  ? 'bg-gold text-gold-foreground hover:bg-gold/90'
                  : 'border border-destructive/40 bg-destructive/10 text-destructive hover:bg-destructive/20'
              "
              :disabled="!canAct"
              @click="askLeave"
            >
              {{ amLast ? t('tournament.recordWin') : t('tournament.bustOut') }}
            </button>
          </div>

          <!-- Управление (админ) -->
          <div v-if="isAdmin" class="mt-4 flex flex-col gap-2 border-t border-border pt-4">
            <p class="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
              {{ t('tournament.manage') }}
            </p>
            <button
              v-if="store.registrationOpen"
              type="button"
              data-testid="tournament-shuffle"
              class="min-h-12 rounded-xl bg-gold px-4 font-semibold text-gold-foreground transition-colors hover:bg-gold/90 disabled:opacity-50"
              :disabled="!canAct || store.participants.length === 0"
              @click="
                ask({
                  action: 'shuffle',
                  title: t('tournament.confirmShuffle.title'),
                  text: shuffleText,
                  confirmLabel: t('tournament.shuffle'),
                })
              "
            >
              {{ t('tournament.shuffle') }}
            </button>
            <button
              type="button"
              data-testid="tournament-end"
              class="min-h-12 rounded-xl bg-secondary px-4 font-semibold transition-colors hover:bg-card disabled:opacity-50"
              :class="
                store.running && store.inGame.length === 0 ? 'text-primary' : 'text-destructive'
              "
              :disabled="!canAct"
              @click="
                ask({
                  action: 'end',
                  title: store.registrationOpen
                    ? t('tournament.confirmEnd.closeTitle')
                    : t('tournament.confirmEnd.endTitle'),
                  text: store.registrationOpen
                    ? t('tournament.confirmEnd.closeText')
                    : t('tournament.confirmEnd.endText'),
                  confirmLabel: t('tournament.confirmEnd.confirm'),
                  danger: true,
                })
              "
            >
              {{ store.registrationOpen ? t('tournament.closeWithoutGame') : t('tournament.end') }}
            </button>
            <p
              v-if="store.running && store.inGame.length > 0"
              class="text-xs text-muted-foreground"
            >
              {{ t('tournament.endHint') }}
            </p>
          </div>
        </BaseCard>

        <!-- Участники: за столами / записавшиеся -->
        <BaseCard aria-labelledby="seating-title">
          <CardTitle id="seating-title">
            {{ store.registrationOpen ? t('tournament.signedUp') : t('tournament.inGame') }}
            <template #hint>{{ store.inGame.length || store.participants.length }}</template>
          </CardTitle>

          <ul v-if="store.registrationOpen" class="flex flex-col gap-2">
            <li v-if="store.participants.length === 0" class="text-sm text-muted-foreground">
              {{ t('tournament.nobodyYet') }}
            </li>
            <li
              v-for="p in store.participants"
              :key="p.player_id"
              class="flex items-center gap-3 rounded-xl bg-secondary px-3 py-2"
              :class="p.telegram_id === store.me?.user_id ? 'ring-1 ring-primary/40' : undefined"
            >
              <PlayerAvatar
                :name="participantName(p)"
                :photo-url="null"
                :player-id="String(p.telegram_id ?? p.player_id)"
                :size="36"
              />
              <span class="min-w-0 flex-1 truncate font-semibold">{{ participantName(p) }}</span>
              <button
                v-if="isAdmin"
                type="button"
                :aria-label="t('tournament.remove', { name: participantName(p) })"
                class="flex size-11 shrink-0 items-center justify-center rounded-xl text-muted-foreground transition-colors hover:bg-card hover:text-destructive"
                :disabled="!canAct"
                @click="askKick(p)"
              >
                <X class="size-5" aria-hidden="true" />
              </button>
            </li>
          </ul>

          <template v-else>
            <p v-if="store.inGame.length === 0" class="text-sm text-muted-foreground">
              {{ t('tournament.allPlaced') }}
            </p>
            <div v-for="tbl in tables" :key="tbl.table" class="mb-3 last:mb-0">
              <h3 v-if="tbl.table" class="mb-2 text-sm font-semibold text-muted-foreground">
                {{ t('tournament.table', { n: tbl.table }) }}
              </h3>
              <ul class="flex flex-col gap-2">
                <li
                  v-for="p in tbl.players"
                  :key="p.player_id"
                  class="flex items-center gap-3 rounded-xl bg-secondary px-3 py-2"
                  :class="
                    p.telegram_id === store.me?.user_id ? 'ring-1 ring-primary/40' : undefined
                  "
                >
                  <span
                    class="w-5 shrink-0 text-center text-sm font-bold text-muted-foreground tabular-nums"
                  >
                    {{ p.position_number ?? '·' }}
                  </span>
                  <PlayerAvatar
                    :name="participantName(p)"
                    :photo-url="null"
                    :player-id="String(p.telegram_id ?? p.player_id)"
                    :size="36"
                  />
                  <span class="min-w-0 flex-1 truncate font-semibold">{{
                    participantName(p)
                  }}</span>
                  <button
                    v-if="isAdmin"
                    type="button"
                    class="flex min-h-11 shrink-0 items-center gap-1.5 rounded-xl px-3 text-sm font-semibold transition-colors"
                    :class="
                      nextRank === 1
                        ? 'text-gold hover:bg-gold/10'
                        : 'text-muted-foreground hover:bg-card hover:text-destructive'
                    "
                    :disabled="!canAct"
                    @click="askKick(p)"
                  >
                    <Crown v-if="nextRank === 1" class="size-4" aria-hidden="true" />
                    <UserX v-else class="size-4" aria-hidden="true" />
                    {{ nextRank === 1 ? t('tournament.win') : t('tournament.knockedOut') }}
                  </button>
                </li>
              </ul>
            </div>
          </template>
        </BaseCard>

        <BaseCard v-if="out.length" aria-labelledby="out-title">
          <CardTitle id="out-title">
            {{ t('tournament.places') }}
            <template #hint>{{ out.length }}</template>
          </CardTitle>
          <ol class="flex flex-col gap-2">
            <li
              v-for="p in out"
              :key="p.player_id"
              class="flex items-center gap-3 rounded-xl px-3 py-2"
              :class="p.rank === 1 ? 'border border-gold/50 bg-gold/10' : 'bg-secondary'"
            >
              <span
                class="w-6 shrink-0 text-center font-bold tabular-nums"
                :class="p.rank === 1 ? 'text-gold' : 'text-muted-foreground'"
              >
                {{ p.rank }}
              </span>
              <span class="min-w-0 flex-1 truncate font-semibold">{{ participantName(p) }}</span>
              <span
                v-if="p.duration_seconds"
                class="shrink-0 text-sm text-muted-foreground tabular-nums"
              >
                {{ formatDuration(p.duration_seconds) }}
              </span>
            </li>
          </ol>
        </BaseCard>
      </div>

      <BottomSheetConfirm
        :open="!!confirm"
        :title="confirm?.title ?? ''"
        :text="confirm?.text"
        :confirm-label="confirm?.confirmLabel"
        :danger="confirm?.danger"
        :loading="!!store.pending"
        :error-text="confirmError"
        @confirm="submit"
        @cancel="close"
      />
    </template>
  </StateView>
</template>
