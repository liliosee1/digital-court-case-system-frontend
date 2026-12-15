import type { Role } from '@/types';
import { DEMO_USERS } from './constants';
import { mocksEnabled } from './api/client';
import { authService } from './api/services/auth';
export function getCurrentRole():Role|null { if(typeof document==='undefined') return null; const value=document.cookie.split('; ').find(x=>x.startsWith('dccs_role='))?.split('=')[1]; return value&&['administrator','registrar','judge','advocate','litigant'].includes(value)?value as Role:null; }
export function setDemoSession(role:Role) { document.cookie=`dccs_role=${role}; path=/; max-age=604800; samesite=lax`; localStorage.setItem('dccs_role',role); }
export function setSession(role:Role,tokens:{access:string;refresh:string}) { setDemoSession(role); localStorage.setItem('dccs_token',tokens.access); localStorage.setItem('dccs_refresh',tokens.refresh); }
export function clearSession(){document.cookie='dccs_role=; path=/; max-age=0';localStorage.removeItem('dccs_role');localStorage.removeItem('dccs_token');localStorage.removeItem('dccs_refresh');}
export async function logout(){if(!mocksEnabled()){const refresh=localStorage.getItem('dccs_refresh');if(refresh)await authService.logout(refresh)}clearSession()}
export function getDemoUser(role:Role){return DEMO_USERS[role];}
