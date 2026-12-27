import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import { registerResettable } from './registry'

/** Сколько тост висит на экране (DESIGN §5a: ~2 с). */
export const TOAST_DURATION = 2000
// Длинный хвост устаревших сообщений бесполезен: лишние отбрасываем
const MAX_QUEUED = 3

export interface Toast {
  id: number
  text: string
}

/** Одна очередь тостов на всё приложение: показывается по одному, по порядку. */
export const useToastStore = defineStore('toast', () => {
  const current = shallowRef<Toast | null>(null)
  let queue: Toast[] = []
  let timer: ReturnType<typeof setTimeout> | null = null
  let seq = 0

  function next(): void {
    timer = null
    current.value = queue.shift() ?? null
    if (current.value) timer = setTimeout(next, TOAST_DURATION)
  }

  function show(text: string): void {
    const toast = { id: ++seq, text }
    if (current.value === null) {
      queue = [toast]
      next()
      return
    }
    // Тот же текст, что сейчас на экране (повторная ничья, двойной тап «Скопировать»):
    // показываем заново и перезапускаем таймер, а не копим копии в очереди
    if (queue.length === 0 && current.value.text === text) {
      if (timer) clearTimeout(timer)
      current.value = toast
      timer = setTimeout(next, TOAST_DURATION)
      return
    }
    if (queue.at(-1)?.text === text) return
    queue = [...queue, toast].slice(-MAX_QUEUED)
  }

  /** Скрыть текущий тост и показать следующий (если есть). */
  function dismiss(): void {
    if (timer) clearTimeout(timer)
    next()
  }

  // Высоты нижних панелей действий (над таб-баром): тост поднимается над самой высокой
  const panels = ref<Record<number, number>>({})
  let panelSeq = 0
  const lift = computed(() => Math.max(0, ...Object.values(panels.value)))

  /** Панель зарегистрирована: возвращает функцию обновления высоты (null — панель скрыта). */
  function registerPanel(): (height: number | null) => void {
    const id = ++panelSeq
    return (height) => {
      const next = { ...panels.value }
      if (height === null) delete next[id]
      else next[id] = height
      panels.value = next
    }
  }

  function reset(): void {
    if (timer) clearTimeout(timer)
    timer = null
    queue = []
    current.value = null
  }
  registerResettable(reset)

  return { current, lift, show, dismiss, registerPanel, reset }
})
