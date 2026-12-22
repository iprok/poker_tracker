import { onScopeDispose, ref, type Ref } from 'vue'

/**
 * Реактивный matchMedia. По умолчанию false (mobile-first): без matchMedia (SSR, тесты)
 * рендерится мобильное представление.
 */
export function useMediaQuery(query: string): Ref<boolean> {
  const matches = ref(false)
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return matches

  const list = window.matchMedia(query)
  matches.value = list.matches
  const onChange = (event: MediaQueryListEvent): void => {
    matches.value = event.matches
  }
  list.addEventListener('change', onChange)
  onScopeDispose(() => list.removeEventListener('change', onChange))
  return matches
}
