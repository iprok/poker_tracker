import { describe, expect, it } from 'vitest'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { authService } from '../authService'
import { http, toApiError } from '../http'

function failed(status: number, data: unknown): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('boom', 'ERR', config, null, response)
}

describe('toApiError', () => {
  it('reads the error envelope', () => {
    const error = toApiError(failed(409, { error: { code: 'no_active_game', message: 'm' } }))
    expect([error.status, error.code, error.message]).toEqual([409, 'no_active_game', 'm'])
  })

  it('falls back to unknown for other bodies and network_error without a response', () => {
    expect(toApiError(failed(500, 'oops')).code).toBe('unknown')
    expect(toApiError(new AxiosError('offline')).code).toBe('network_error')
  })
})

describe('authService.loginUrl', () => {
  it('uses the same API base as authenticated requests', () => {
    expect(http.getUri({ url: '/auth/me' })).toBe(`${__API_BASE__}/auth/me`)
  })

  it('prefixes the app base so the backend accepts the redirect', () => {
    expect(authService.loginUrl('/stats')).toBe(
      `${__API_BASE__}/auth/telegram/start?redirect=${encodeURIComponent(`${import.meta.env.BASE_URL}stats`)}`,
    )
  })
})
