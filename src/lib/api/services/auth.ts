import { request } from '../client';
import type { Role } from '@/types';
export interface TokenResponse { access:string; refresh:string; role:Role; full_name:string }
export interface RegistrationInput {full_name:string;email:string;phone:string;requested_role:'judge'|'registrar'|'advocate';password:string;confirm_password:string}
export const authService = {
  async login(email:string,password:string){return request<TokenResponse>('/auth/token/',{method:'POST',body:JSON.stringify({email,password})})},
  async me(){return request<{id:number;full_name:string;email:string;role:Role}>('/auth/me/')},
  async register(data:RegistrationInput){return request<{detail:string;status:string}>('/auth/register/',{method:'POST',body:JSON.stringify(data)})},
  async logout(refresh:string){try{await request('/auth/logout/',{method:'POST',body:JSON.stringify({refresh})})}catch{/* best-effort */}},
  async setPassword(uid:string,token:string,password:string){return request<{detail:string}>('/auth/set-password/',{method:'POST',body:JSON.stringify({uid,token,password})})},
};
