import { request } from '../client';

export interface DashboardSummary {
  cases: { total:number; by_status:Record<string,number>; pending:number; active:number; closed:number; with_judge:number };
  hearings: { upcoming_count:number; this_week:number; upcoming:Array<{id:number;case_id:number;case_number:string;hearing_date:string;hearing_time:string;courtroom:string|null;judge:string|null;status:string}> };
  recent_activity:Array<{case_id:number;case_number:string;action:string;description:string;user:string|null;created_at:string}>;
  monthly:Array<{month:string;count:number}>;
  users?:{total:number;judges:number;advocates:number;registrars:number;pending_applications:number};
}
export const dashboardService = { summary: () => request<DashboardSummary>('/dashboard/summary/') };
