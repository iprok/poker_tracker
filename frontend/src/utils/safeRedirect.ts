import type { Router } from 'vue-router'

// Только внутренний путь: начинается с одного «/», без «\» и пробельных/управляющих символов
const SAFE_PATH = /^\/(?!\/)[^\\\s\p{Cc}]*$/u
const MAX_LENGTH = 512

/** Зеркалит backend-валидацию redirect и дополнительно требует существующий маршрут. */
export function safeRedirect(raw: unknown, router: Pick<Router, 'resolve'>): string {
  if (typeof raw !== 'string' || raw.length > MAX_LENGTH || !SAFE_PATH.test(raw)) return '/'
  try {
    const resolved = router.resolve(raw)
    if (resolved.matched.length === 0 || resolved.name === 'not-found') return '/'
    return raw
  } catch {
    return '/'
  }
}

/** Адрес страницы входа; `redirect` не указываем для «/» — это и так цель по умолчанию. */
export function loginLocation(
  raw: unknown,
  router: Pick<Router, 'resolve'>,
): { path: '/login'; query?: { redirect: string } } {
  const redirect = safeRedirect(raw, router)
  return redirect === '/' ? { path: '/login' } : { path: '/login', query: { redirect } }
}
