import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { routes } from '@/router/routes'
import { loginLocation, safeRedirect } from '../safeRedirect'

const router = createRouter({ history: createMemoryHistory(), routes })

describe('safeRedirect', () => {
  it('keeps known in-app paths', () => {
    expect(safeRedirect('/stats', router)).toBe('/stats')
    expect(safeRedirect('/tournaments/3', router)).toBe('/tournaments/3')
  })

  it.each(['//evil.example', 'https://evil.example', '/\\evil', '/nope/deep', 42, '/a b'])(
    'falls back to / for %s',
    (raw) => {
      expect(safeRedirect(raw, router)).toBe('/')
    },
  )

  it('omits redirect for the home page', () => {
    expect(loginLocation('/', router)).toEqual({ path: '/login' })
    expect(loginLocation('/stats', router)).toEqual({
      path: '/login',
      query: { redirect: '/stats' },
    })
  })
})
