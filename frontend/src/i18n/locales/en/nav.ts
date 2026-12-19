import type schema from '../ru/nav'

export default {
  game: 'Game',
  stats: 'Stats',
  club: 'Club',
  tournaments: 'Tournaments',
  mainNavigation: 'Main navigation',
  dots: {
    game: 'game in progress',
    tournamentRunning: 'tournament in progress',
    tournamentRegistration: 'tournament registration is open',
  },
  pages: {
    login: { title: 'Sign in' },
    game: { title: 'Game', subtitle: 'Buy-ins and cash-outs at the table' },
    stats: { title: 'Stats', subtitle: 'Players’ profit and ROI' },
    club: { title: 'Club', subtitle: 'Cash game infographics' },
    tournaments: { title: 'Tournaments', subtitle: 'Registration, seating and results' },
    tournament: { title: 'Tournament' },
    profile: { title: 'Profile' },
    notFound: { title: 'Page not found' },
  },
  notFound: { heading: 'Page not found', toGame: 'Back to the game' },
} satisfies typeof schema
