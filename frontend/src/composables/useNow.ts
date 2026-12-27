import { onScopeDispose, ref, type Ref } from 'vue'

/** Текущее время, тикает раз в секунду — для живого таймера игры. */
export function useNow(): Ref<number> {
  const now = ref(Date.now())
  const timer = setInterval(() => (now.value = Date.now()), 1000)
  onScopeDispose(() => clearInterval(timer))
  return now
}
