import { http } from './http'
import type { ClubStats } from '@/types/club'

export const clubService = {
  async get(period: { from: string | null; to: string | null }): Promise<ClubStats> {
    const params: Record<string, string> = {}
    if (period.from) params.from = period.from
    if (period.to) params.to = period.to
    const { data } = await http.get<ClubStats>('/club', { params })
    return data
  },
}
