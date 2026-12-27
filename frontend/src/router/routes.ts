import type { RouteRecordRaw } from 'vue-router'

export const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guestOnly: true, title: 'nav.pages.login.title' },
  },
  {
    path: '/',
    component: () => import('@/layouts/AppLayout.vue'),
    children: [
      {
        path: '',
        name: 'game',
        component: () => import('@/views/GameView.vue'),
        meta: {
          requiresAuth: true,
          title: 'nav.pages.game.title',
          subtitle: 'nav.pages.game.subtitle',
          root: true,
        },
      },
      {
        path: 'stats',
        name: 'stats',
        component: () => import('@/views/StatsView.vue'),
        meta: {
          requiresAuth: true,
          title: 'nav.pages.stats.title',
          subtitle: 'nav.pages.stats.subtitle',
          root: true,
        },
      },
      {
        path: 'club',
        name: 'club',
        component: () => import('@/views/ClubView.vue'),
        meta: {
          requiresAuth: true,
          title: 'nav.pages.club.title',
          subtitle: 'nav.pages.club.subtitle',
          root: true,
        },
      },
      {
        path: 'tournaments',
        name: 'tournaments',
        component: () => import('@/views/TournamentsView.vue'),
        meta: {
          requiresAuth: true,
          title: 'nav.pages.tournaments.title',
          subtitle: 'nav.pages.tournaments.subtitle',
          root: true,
        },
      },
      {
        path: 'tournaments/:tournamentId(\\d+)',
        name: 'tournament-detail',
        component: () => import('@/views/TournamentDetailView.vue'),
        meta: { requiresAuth: true, title: 'nav.pages.tournament.title', parent: '/tournaments' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/ProfileView.vue'),
        meta: { requiresAuth: true, title: 'nav.pages.profile.title', root: true },
      },
      {
        path: ':pathMatch(.*)*',
        name: 'not-found',
        component: () => import('@/views/NotFoundView.vue'),
        meta: { title: 'nav.pages.notFound.title' },
      },
    ],
  },
]
