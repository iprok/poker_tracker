import { describe, expect, it } from 'vitest'
import { newOperationId } from '../operationId'

describe('newOperationId', () => {
  it('makes distinct ids the server accepts', () => {
    const a = newOperationId()
    expect(a).toMatch(/^[0-9a-f]{32}$/)
    expect(newOperationId()).not.toBe(a)
  })
})
