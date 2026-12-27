import { computed, ref, shallowRef, type ComputedRef, type Ref } from 'vue'

export interface AsyncState<T> {
  data: Ref<T | null>
  isLoading: Ref<boolean>
  error: Ref<Error | null>
  isEmpty: ComputedRef<boolean>
  run: () => Promise<void>
  retry: () => Promise<void>
}

export function useAsyncState<T>(fn: () => Promise<T>): AsyncState<T> {
  const data = shallowRef<T | null>(null) as Ref<T | null>
  const isLoading = ref(false)
  const error = shallowRef<Error | null>(null)
  // Счётчик вызовов: ответ устаревшего run не должен затирать более свежий
  let callId = 0

  const isEmpty = computed(
    () =>
      !isLoading.value &&
      error.value === null &&
      data.value !== null &&
      Array.isArray(data.value) &&
      data.value.length === 0,
  )

  async function run(): Promise<void> {
    const id = ++callId
    isLoading.value = true
    error.value = null
    try {
      const result = await fn()
      if (id !== callId) return
      data.value = result
    } catch (e) {
      if (id !== callId) return
      error.value = e instanceof Error ? e : new Error(String(e))
    } finally {
      if (id === callId) isLoading.value = false
    }
  }

  return { data, isLoading, error, isEmpty, run, retry: run }
}
