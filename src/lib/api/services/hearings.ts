import type { Hearing, Paginated } from '@/types';
import { hearings } from '../mocks/data';
import { delay, request, mocksEnabled } from '../client';

export const hearingsService = {
  async list(params: Record<string, string | number | undefined> = {}): Promise<Paginated<Hearing>> {
    if (mocksEnabled()) { await delay(); return { results: hearings, count: hearings.length }; }
    const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined).map(([k, v]) => [k, String(v)]));
    return request(`/hearings/?${query}`);
  },
  async create(data: Partial<Hearing>) {
    return request<Hearing>('/hearings/', { method: 'POST', body: JSON.stringify(data) });
  },
};
