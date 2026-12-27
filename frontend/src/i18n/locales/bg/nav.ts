import type schema from '../ru/nav'

export default {
  game: 'Игра',
  stats: 'Статистика',
  club: 'Клуб',
  tournaments: 'Турнири',
  mainNavigation: 'Основна навигация',
  dots: {
    game: 'тече игра',
    tournamentRunning: 'тече турнир',
    tournamentRegistration: 'отворена е регистрация за турнир',
  },
  pages: {
    login: { title: 'Вход' },
    game: { title: 'Игра', subtitle: 'Бай-ини и изходи на масата' },
    stats: { title: 'Статистика', subtitle: 'Печалба и ROI на играчите' },
    club: { title: 'Клуб', subtitle: 'Инфографика на кеш игрите' },
    tournaments: { title: 'Турнири', subtitle: 'Регистрация, разпределение и резултати' },
    tournament: { title: 'Турнир' },
    profile: { title: 'Профил' },
    notFound: { title: 'Страницата не е намерена' },
  },
  notFound: { heading: 'Страницата не е намерена', toGame: 'Към играта' },
} satisfies typeof schema
