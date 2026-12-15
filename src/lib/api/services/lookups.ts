import { request } from '../client';

export interface LookupPerson { id: number; full_name: string }
export interface LookupParty extends LookupPerson { party_type: string }
export interface LookupCourtroom { id: number; name: string; status: string }
export interface LookupCase { id: number; case_number: string; title: string; status: string }

export const lookupsService = {
  judges: () => request<LookupPerson[]>('/lookups/judges/'),
  advocates: () => request<LookupPerson[]>('/lookups/advocates/'),
  parties: () => request<LookupParty[]>('/lookups/parties/'),
  courtrooms: () => request<LookupCourtroom[]>('/lookups/courtrooms/'),
  cases: () => request<LookupCase[]>('/lookups/cases/'),
};
