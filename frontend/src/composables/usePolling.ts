import { onBeforeUnmount, onMounted } from 'vue'

/**
 * Периодический вызов, пока вкладка видима; при возврате на вкладку — сразу.
 * Живых обновлений (WebSocket) нет: так видны действия других игроков и бота.
 */
export function usePolling(fn: () => unknown, intervalMs: number): void {
  let timer: ReturnType<typeof setInterval> | null = null
  const onVisible = (): void => {
    if (!document.hidden) void fn()
  }

  onMounted(() => {
    timer = setInterval(() => {
      if (!document.hidden) void fn()
    }, intervalMs)
    document.addEventListener('visibilitychange', onVisible)
  })
  onBeforeUnmount(() => {
    if (timer !== null) clearInterval(timer)
    document.removeEventListener('visibilitychange', onVisible)
  })
}
