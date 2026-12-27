import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    guestOnly?: boolean
    /** Ключ i18n заголовка страницы. */
    title?: string
    /** Ключ i18n подзаголовка в шапке страницы. */
    subtitle?: string
    /** Куда вести стрелку «назад» при прямом заходе (нет истории браузера). */
    parent?: string
    /** Корневая вкладка нижней навигации: стрелка «назад» не показывается. */
    root?: boolean
  }
}
