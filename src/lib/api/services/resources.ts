import { users, parties, courtrooms } from '../mocks/data';
import { delay, request, mocksEnabled } from '../client';
import type { Paginated, Role } from '@/types';

export interface ReportSummary { total_cases:number; active_cases:number; assigned_cases:number; adjourned_cases:number; hearings_this_week:number; decided_cases:number; monthly:number[] }
export const resourcesService = {
  async list(kind:'users'|'parties'|'courtrooms', page=1) {
    if (mocksEnabled()) { await delay(); const rows=kind==='users'?users:kind==='parties'?parties:courtrooms; return {results:rows,count:rows.length}; }
    return request<Paginated<unknown>>(`/${kind}/?page=${page}`);
  },
  async create(kind:'users'|'parties'|'courtrooms',data:Record<string,string|number>) {
    if(!mocksEnabled()) return request(`/${kind}/`,{method:'POST',body:JSON.stringify(data)});
    await delay(); const now=new Date().toISOString();
    if(kind==='users'){const role=data.role as Role;const item={id:Math.max(0,...users.map(x=>x.id))+1,full_name:String(data.full_name),email:String(data.email),phone:String(data.phone||''),role,role_id:({administrator:1,registrar:2,judge:3,advocate:4,litigant:5} as Record<Role,number>)[role],created_at:now,updated_at:now,approval_status:'approved' as const};users.push(item);return item;}
    if(kind==='parties'){const item={id:Math.max(0,...parties.map(x=>x.id))+1,full_name:String(data.full_name),party_type:String(data.party_type),phone:String(data.phone||''),email:String(data.email||''),address:String(data.address||''),created_at:now};parties.push(item);return item;}
    const item={id:Math.max(0,...courtrooms.map(x=>x.id))+1,name:String(data.name),location:String(data.location),capacity:Number(data.capacity),status:String(data.status||'Available')};courtrooms.push(item);return item;
  },
  async summary():Promise<ReportSummary> { return request<ReportSummary>('/reports/summary/'); },
};
