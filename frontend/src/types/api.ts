/** Ответы backend (`/api/*`). Поля — как в JSON, snake_case. */

export interface CurrentUser {
  telegram_id: number
  name: string
  username: string | null
}

export interface AuthConfig {
  telegram_enabled: boolean
  dev_login_enabled: boolean
  dev_users: DevUser[]
}

export type DevUser = 'dev1' | 'dev2' | 'dev3'

export interface GameRules {
  chip_count: number
  chip_value: number
  currency: string
  quit_step: number
  /** Сколько стандартных закупов можно записать за раз. */
  max_buyins: number
  /** Больше этого за один выход вывести нельзя. */
  max_quit_chips: number
}

export interface GamePlayer {
  user_id: number
  name: string
  buyin_count: number
  buyin_chips: number
  buyin_amount: number
  quit_count: number
  quit_chips: number
  quit_amount: number
  /** Выходы − закупы: плюс — банк должен игроку, минус — игрок банку. */
  balance: number
  in_game: boolean
}

export interface Game {
  id: number
  start_time: string
  duration_seconds: number
  bank_chips: number
  bank_amount: number
  players: GamePlayer[]
  /** Добор в банк от фейкового игрока; в players его нет. */
  ludoman_chips: number
  ludoman_amount: number
}

export interface GameEnvelope {
  rules: GameRules
  me: { user_id: number; name: string; can_act: boolean; is_admin: boolean }
  game: Game | null
}

export interface UserInfo {
  user_id: number
  username: string | null
}

export const ACTION_BUYIN = 1
export const ACTION_QUIT = 2

export interface PlayerAction {
  game_id: number
  /** 1 — закуп, 2 — выход (прочие действия backend отдаёт как 0). */
  action: number
  amount: number | null
  /** Unix-время в секундах. */
  timestamp: number
}

export type TournamentStatus = 'Pending' | 'Active' | 'Completed'

export interface Tournament {
  id: number
  created_at: string
  start_time: string | null
  end_time: string | null
  is_shuffled: boolean
  duration: string | null
  status: TournamentStatus
  winners: string[]
  total_players: number
}

export type ParticipantStatus = 'Registered' | 'Active' | 'Eliminated'

export interface TournamentParticipant {
  player_id: number
  telegram_id: number | null
  username: string | null
  name: string | null
  rank: number | null
  table_number: number | null
  position_number: number | null
  duration_seconds: number | null
  created_at: string
  ended_at: string | null
  status: ParticipantStatus
}

export interface TournamentDetail extends Tournament {
  participants: TournamentParticipant[]
}

export interface TournamentEnvelope {
  me: { user_id: number; can_act: boolean; is_admin: boolean }
  /** Открытый турнир (регистрация или идёт); null — сейчас турнира нет. */
  tournament: TournamentDetail | null
}

/** Мой результат в завершённом турнире (`/api/stats/me/tournaments`). */
export interface MyTournamentResult {
  tournament_id: number
  start_time: string | null
  end_time: string
  /** Занятое место, 1 — победа. */
  rank: number
  total_players: number
  duration_seconds: number | null
}
