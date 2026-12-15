export class ApiError extends Error {
  constructor(message:string, public status:number, public errors:Record<string,string[]>={}, public code?:string) {
    super(message);
    this.name='ApiError';
  }
}
const API_URL=process.env.NEXT_PUBLIC_API_URL||'http://localhost:8000/api';
function getToken(){return typeof window!=='undefined'?localStorage.getItem('dccs_token'):null}
function getRefreshToken(){return typeof window!=='undefined'?localStorage.getItem('dccs_refresh'):null}
function forceSignOut(){if(typeof window==='undefined')return;localStorage.removeItem('dccs_token');localStorage.removeItem('dccs_refresh');localStorage.removeItem('dccs_role');document.cookie='dccs_role=; path=/; max-age=0';window.location.assign('/login')}
async function refreshAccessToken():Promise<string|null>{const refresh=getRefreshToken();if(!refresh)return null;try{const res=await fetch(`${API_URL}/auth/token/refresh/`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh})});if(!res.ok)return null;const body=await res.json() as {access:string};localStorage.setItem('dccs_token',body.access);return body.access}catch{return null}}
export async function request<T>(path:string,init:RequestInit={},retried=false):Promise<T>{const token=getToken();const headers=new Headers(init.headers);if(!headers.has('Content-Type'))headers.set('Content-Type','application/json');if(token)headers.set('Authorization',`Bearer ${token}`);const response=await fetch(`${API_URL}${path}`,{...init,headers,cache:'no-store'});if(response.status===401&&!retried&&(!path.startsWith('/auth/')||path==='/auth/me/')){const newToken=await refreshAccessToken();if(newToken)return request<T>(path,init,true);forceSignOut()}if(!response.ok){let message='Request failed',errors:Record<string,string[]>={},code:string|undefined;try{const body=await response.json() as {detail?:string;code?:string;errors?:Record<string,unknown>};message=body.detail||message;code=body.code;const rawErrors=body.errors||Object.fromEntries(Object.entries(body).filter(([key])=>key!=='detail'&&key!=='code'));for(const [field,value] of Object.entries(rawErrors)){if(field==='non_field_errors')continue;errors[field]=Array.isArray(value)?value.map(String):[String(value)]}if(code)message=`${body.detail} [${code}]`}catch{}throw new ApiError(message,response.status,errors,code)}return response.json() as Promise<T>}
export const mocksEnabled=()=>process.env.NEXT_PUBLIC_USE_MOCKS==='true';
export const delay=(ms=320)=>new Promise(resolve=>setTimeout(resolve,ms));
