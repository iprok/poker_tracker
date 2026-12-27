import axios, { AxiosError, isCancel, type AxiosResponse } from 'axios'

export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

let unauthorizedHandler: ((error: ApiError) => void) | null = null

/** Точка расширения: main.ts подключает обработку 401 без циклического импорта. */
export function setUnauthorizedHandler(handler: ((error: ApiError) => void) | null): void {
  unauthorizedHandler = handler
}

export const http = axios.create({
  baseURL: __API_BASE__,
  withCredentials: true,
  timeout: 10000,
  headers: { 'X-Requested-With': 'poker-spa' },
})

interface Envelope {
  error: { code: string; message?: string }
}

function isEnvelope(data: unknown): data is Envelope {
  if (typeof data !== 'object' || data === null || !('error' in data)) return false
  const error = (data as { error: unknown }).error
  return (
    typeof error === 'object' &&
    error !== null &&
    typeof (error as { code?: unknown }).code === 'string'
  )
}

export function toApiError(error: AxiosError): ApiError {
  const response = error.response
  if (!response) return new ApiError(0, 'network_error', error.message)
  if (isEnvelope(response.data)) {
    const { code, message } = response.data.error
    return new ApiError(response.status, code, message ?? code)
  }
  return new ApiError(response.status, 'unknown', error.message)
}

http.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: unknown) => {
    // Отмена (AbortController) — не сетевая ошибка: пробрасываем как есть
    if (isCancel(error) || !(error instanceof AxiosError)) throw error
    const apiError = toApiError(error)
    // 401 на /auth/* обрабатывают auth-store и guard, иначе возможен цикл редиректов
    if (apiError.status === 401 && !error.config?.url?.startsWith('/auth/')) {
      unauthorizedHandler?.(apiError)
    }
    throw apiError
  },
)
