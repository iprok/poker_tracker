import { createRouter, createWebHistory } from 'vue-router'
import { routes } from './routes'
import { createAuthGuard } from './authGuard'
import { t } from '@/i18n'
import { documentTitle } from '@/utils/brand'

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

router.beforeEach(createAuthGuard(router))

router.afterEach((to) => {
  document.title = documentTitle(to.meta.title ? t(to.meta.title) : undefined)
})
