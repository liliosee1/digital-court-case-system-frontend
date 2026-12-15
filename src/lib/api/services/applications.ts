import { request } from '../client';

export interface Application { id:number; full_name:string; email:string; phone:string; requested_role:string; approval_status:string; submitted_at:string; reviewed_by:string|null; reviewed_at:string|null; rejection_reason:string }
export interface ApplicationPage { results:Application[]; count:number; pending_count:number }
export const applicationsService = {
  list: (status='pending', search='', page=1) => request<ApplicationPage>(`/account-applications/?status=${encodeURIComponent(status)}&search=${encodeURIComponent(search)}&page=${page}`),
  get: (id:number) => request<Application>(`/account-applications/${id}/`),
  approve: (id:number) => request<Application>(`/account-applications/${id}/approve/`,{method:'POST',body:'{}'}),
  reject: (id:number,reason='') => request<Application>(`/account-applications/${id}/reject/`,{method:'POST',body:JSON.stringify({reason})}),
};
