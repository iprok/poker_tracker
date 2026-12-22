/**
 * Случайный ID операции: сервер по нему узнаёт повтор запроса, ответ на который потерялся.
 * `crypto.randomUUID` есть только в secure context, а dev-сервер с телефона открывают по http.
 */
export function newOperationId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
}
