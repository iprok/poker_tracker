import type { ParticipantStatus, TournamentParticipant, TournamentStatus } from '@/types/api'

/** `label` — ключ i18n. */
export const TOURNAMENT_STATUS: Record<TournamentStatus, { label: string; tone: string }> = {
  Pending: { label: 'tournament.status.Pending', tone: 'border-border text-muted-foreground' },
  Active: {
    label: 'tournament.status.Active',
    tone: 'border-primary/40 bg-primary/10 text-primary',
  },
  Completed: { label: 'tournament.status.Completed', tone: 'border-gold/40 bg-gold/10 text-gold' },
}

/** Ключи i18n статусов участника. */
export const PARTICIPANT_STATUS: Record<ParticipantStatus, string> = {
  Registered: 'tournament.participantStatus.Registered',
  Active: 'tournament.participantStatus.Active',
  Eliminated: 'tournament.participantStatus.Eliminated',
}

/** Сначала места по возрастанию, затем без места — по времени регистрации. */
export function sortParticipants(list: TournamentParticipant[]): TournamentParticipant[] {
  return [...list].sort((a, b) => {
    if (a.rank !== null && b.rank !== null) return a.rank - b.rank
    if (a.rank !== null) return -1
    if (b.rank !== null) return 1
    return Date.parse(a.created_at) - Date.parse(b.created_at)
  })
}

export function participantName(p: TournamentParticipant): string {
  return p.name || p.username || String(p.player_id)
}

export interface SeatingTable {
  table: number
  players: TournamentParticipant[]
}

/** Оставшиеся в игре по столам и местам; без рассадки — один «стол» с номером 0. */
export function seating(list: TournamentParticipant[]): SeatingTable[] {
  const tables = new Map<number, TournamentParticipant[]>()
  for (const p of list) {
    if (p.status !== 'Active') continue
    const table = p.table_number ?? 0
    tables.set(table, [...(tables.get(table) ?? []), p])
  }
  return [...tables]
    .sort(([a], [b]) => a - b)
    .map(([table, players]) => ({
      table,
      players: players.sort((a, b) => (a.position_number ?? 0) - (b.position_number ?? 0)),
    }))
}

/** Выбывшие от последних мест к первым — как они вылетали, лучшие внизу списка не теряются. */
export function eliminated(list: TournamentParticipant[]): TournamentParticipant[] {
  return list
    .filter((p) => p.status === 'Eliminated' && p.rank !== null)
    .sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0))
}
