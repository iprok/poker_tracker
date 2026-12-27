// Реестр сбросов: stores с пользовательскими данными регистрируются здесь,
// чтобы logout/401 очищали их, не создавая циклических импортов с auth-store.
const resettables = new Set<() => void>()

/** Возвращает функцию отписки (для тестов и HMR). */
export function registerResettable(reset: () => void): () => void {
  resettables.add(reset)
  return () => {
    resettables.delete(reset)
  }
}

export function resetAll(): void {
  for (const reset of resettables) {
    // Сбой одного store не должен оставить данные других после выхода
    try {
      reset()
    } catch (e) {
      console.error('reset failed', e)
    }
  }
}
