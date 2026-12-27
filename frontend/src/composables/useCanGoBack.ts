import { computed, type ComputedRef } from 'vue'
import { useRoute } from 'vue-router'

/** `history.state.back` — null на первой записи истории; зависит от маршрута для реактивности. */
export function useCanGoBack(): ComputedRef<boolean> {
  const route = useRoute()
  return computed(() => {
    void route.fullPath
    return typeof window.history.state?.back === 'string'
  })
}
