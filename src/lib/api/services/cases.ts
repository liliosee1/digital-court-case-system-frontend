import type { CaseRecord, Paginated, CaseHistory, CaseStatus } from '@/types';
import { cases, history } from '../mocks/data';
import { delay, request, mocksEnabled } from '../client';

export const casesService = {
  async list(params: Record<string, string | number | undefined> = {}): Promise<Paginated<CaseRecord>> {
    if (mocksEnabled()) {
      await delay();
      let rows = [...cases];
      const search = String(params.search || '').toLowerCase();
      if (search) rows = rows.filter((x) => (x.case_number + x.title + x.judge).toLowerCase().includes(search));
      if (params.status) rows = rows.filter((x) => x.status === params.status);
      if (params.type) rows = rows.filter((x) => x.case_type === params.type);
      if (params.assigned_judge) rows = rows.filter((x) => x.assigned_judge_id === Number(params.assigned_judge));
      return { results: rows, count: rows.length };
    }
    const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined).map(([k, v]) => [k, String(v)]));
    return request(`/cases/?${query}`);
  },
  async get(id: string | number): Promise<CaseRecord> {
    if (mocksEnabled()) { await delay(); const item = cases.find((x) => x.id === Number(id)); if (!item) throw Error('Case not found'); return item; }
    return request(`/cases/${id}/`);
  },
  async create(data: Partial<CaseRecord> & { participant_ids?: number[] }) {
    const { title, case_type, description, filing_date, participant_ids } = data;
    return request<CaseRecord>('/cases/', { method: 'POST', body: JSON.stringify({ title, case_type, description, filing_date, participant_ids }) });
  },
  async update(id: number, data: Record<string, unknown>) {
    return request<CaseRecord>(`/cases/${id}/`, { method: 'PATCH', body: JSON.stringify(data) });
  },
  async assignJudge(id: number, judgeId: number) {
    return request(`/cases/${id}/assign-judge/`, { method: 'POST', body: JSON.stringify({ assigned_judge_id: judgeId }) });
  },
  async updateStatus(id: number, status: CaseStatus, reason: string) {
    return request(`/cases/${id}/status/`, { method: 'PATCH', body: JSON.stringify({ status, reason }) });
  },
  async timeline(id: number) {
    if (mocksEnabled()) { await delay(150); return history.filter((x) => x.case_id === id); }
    return request<CaseHistory[]>(`/cases/${id}/history/`);
  },
};
