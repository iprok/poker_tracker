export interface ClubPlayer {
  user_id: number
  name: string
  games: number
  evenings: number
  buyin_count: number
  quit_count: number
  buyin_sum: number
  quit_sum: number
  pl: number
  roi: number
  win_rate: number
  buyin_per_game: number
}

export interface EveningResult {
  user_id: number
  name: string
  /** YYYY-MM-DD: дата вечера, ночь после полуночи относится к нему же. */
  date: string
  pl: number
}

export interface Streak {
  user_id: number
  name: string
  length: number
}

export interface ClubStats {
  currency: string
  period: { from: string | null; to: string | null }
  overview: {
    evenings: number
    games: number
    players: number
    buyin_count: number
    quit_count: number
    operations: number
    buyin_sum: number
    quit_sum: number
    ludoman_sum: number
    ludoman_count: number
    bank_left: number
    players_pl: number
    avg_buyins_per_player_game: number
    avg_buyin: number
    avg_players_per_evening: number
    avg_bank_per_evening: number
  }
  players: ClubPlayer[]
  records: {
    top_win_evenings: EveningResult[]
    top_loss_evenings: EveningResult[]
    biggest_quit: {
      user_id: number
      name: string
      date: string
      amount: number
      chips: number | null
    } | null
    biggest_bank: { date: string; amount: number; players: number } | null
    most_players: { date: string; players: number } | null
    win_streaks: Streak[]
    loss_streaks: Streak[]
  }
  activity: {
    months: { month: string; buyin_sum: number; evenings: number }[]
    /** Пн..Вс: число игровых вечеров. */
    weekdays: number[]
    /** 0..23 по местному времени клуба: число закупов. */
    hours: number[]
  }
}
