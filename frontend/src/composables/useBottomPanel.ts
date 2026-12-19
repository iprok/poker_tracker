import { onBeforeUnmount, onMounted, watch, type Ref } from 'vue'
import { useToastStore } from '@/stores/toast'

/**
 * Нижняя фиксированная панель действий: сообщает свою высоту, чтобы тост
 * появлялся над ней, а не поверх кнопок (DESIGN §5a).
 */
export function useBottomPanel(el: Ref<HTMLElement | null>, active?: Ref<boolean>): void {
  const update = useToastStore().registerPanel()
  let observer: ResizeObserver | null = null

  const measure = (): void => {
    const visible = active ? active.value : true
    update(visible && el.value ? el.value.offsetHeight : null)
  }

  onMounted(() => {
    measure()
    if (typeof ResizeObserver !== 'undefined' && el.value) {
      observer = new ResizeObserver(measure)
      observer.observe(el.value)
    }
  })
  if (active) watch(active, measure, { flush: 'post' })
  onBeforeUnmount(() => {
    observer?.disconnect()
    update(null)
  })
}
