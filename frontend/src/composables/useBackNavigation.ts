import { computed, type ComputedRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useCanGoBack } from './useCanGoBack'

/**
 * Стрелка «назад»: по истории браузера, а при прямом заходе на вложенный маршрут
 * (истории нет) — «вверх» на его `meta.parent` через replace.
 */
export function useBackNavigation(): {
  visible: ComputedRef<boolean>
  goBack: () => Promise<void> | void
} {
  const route = useRoute()
  const router = useRouter()
  const canGoBack = useCanGoBack()
  const visible = computed(
    () => !route.meta.root && (canGoBack.value || typeof route.meta.parent === 'string'),
  )

  function goBack(): Promise<void> | void {
    if (canGoBack.value) return router.back()
    const parent = route.meta.parent
    if (typeof parent === 'string') return router.replace(parent).then(() => undefined)
  }

  return { visible, goBack }
}
