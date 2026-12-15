'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button, Card, FormField, Input } from '@/components/ui';
import { FlagMark } from '@/components/layout/FlagMark';
import { clearSession, setDemoSession, setSession } from '@/lib/auth';
import { authService } from '@/lib/api/services/auth';
import { mocksEnabled, ApiError } from '@/lib/api/client';
import type { Role } from '@/types';

const schema = z.object({ email:z.string().email('Enter a valid email address'), password:z.string().min(1,'Enter your password') });
type Values = z.infer<typeof schema>;
function roleFromEmail(email:string):Role { return email.startsWith('admin')?'administrator':email.startsWith('judge')?'judge':email.startsWith('advocate')?'advocate':'registrar'; }
function homeFor(role:Role) { return role==='judge'?'/my-cases':role==='advocate'?'/authorised-cases':'/dashboard'; }

export default function LoginPage() {
  const form=useForm<Values>({resolver:zodResolver(schema),defaultValues:{email:mocksEnabled()?'registrar@gasabo.gov.rw':'',password:mocksEnabled()?'password':''}});
  const [loginError,setLoginError]=useState('');
  useEffect(()=>{if(mocksEnabled()||!localStorage.getItem('dccs_token'))return;authService.me().then(me=>{const access=localStorage.getItem('dccs_token');const refresh=localStorage.getItem('dccs_refresh');if(access&&refresh){setSession(me.role,{access,refresh});window.location.replace(homeFor(me.role))}}).catch(()=>clearSession())},[]);
  async function onSubmit(values:Values) {
    setLoginError('');
    if(mocksEnabled()){const role=roleFromEmail(values.email);setDemoSession(role);window.location.assign(homeFor(role));return;}
    try {
      const {access,refresh}=await authService.login(values.email,values.password);
      localStorage.setItem('dccs_token',access); localStorage.setItem('dccs_refresh',refresh);
      const me=await authService.me(); setSession(me.role,{access,refresh}); window.location.assign(homeFor(me.role));
    } catch(error) {
      localStorage.removeItem('dccs_token');localStorage.removeItem('dccs_refresh');
      const message=error instanceof ApiError?error.message:'Unable to sign in.';
      setLoginError(message.includes('account_pending')?'Your account is awaiting administrator approval.':message.includes('account_rejected')?'Your account application was not approved. Please contact the court administrator.':message);
    }
  }
  return <main className="grid min-h-screen bg-page-bg lg:grid-cols-2">
    <section className="flex min-h-[390px] flex-col justify-between bg-navy p-8 text-white sm:p-12 lg:min-h-screen lg:p-16"><div className="flex items-center gap-3.5"><FlagMark className="!h-10 !w-14"/><b className="text-[15px] leading-[1.3]">Republic of Rwanda<br/>Judiciary · Gasabo Primary Court</b></div><div className="my-10 max-w-[510px]"><h1 className="text-[28px] font-bold leading-[1.18] sm:text-[36px]">Digital Court Case Tracking and Scheduling System</h1><p className="mt-5 max-w-[460px] text-base leading-6 text-[#C9D6E8]">Find a case, its current status and its assigned judge in one place.</p></div><div className="h-1.5 bg-[linear-gradient(90deg,#00A1DE_50%,#FAD201_50%_75%,#20603D_75%)]"/></section>
    <section className="flex items-center justify-center p-5 sm:p-12"><div className="w-full max-w-[400px]"><Card className="flex flex-col gap-[18px] !p-6 sm:!p-8"><h2 className="!m-0 text-[20px] font-bold">Sign in</h2><Link href="/register" className="text-sm font-semibold text-navy hover:underline">Request an account</Link>
      <form onSubmit={form.handleSubmit(onSubmit)} className="grid gap-[18px]"><FormField label="Email" error={form.formState.errors.email?.message}><Input type="email" autoComplete="username" placeholder="name@judiciary.example" {...form.register('email')}/></FormField><FormField label="Password" error={form.formState.errors.password?.message}><Input type="password" autoComplete="current-password" placeholder="Enter your password" {...form.register('password')}/></FormField>{loginError&&<p role="alert" className="text-sm text-red-600">{loginError}</p>}<Button type="submit" disabled={form.formState.isSubmitting}>Log in</Button></form>
      <hr className="w-full border-0 border-t border-border"/><Link href="/track" className="flex min-h-11 items-center justify-center rounded-md border border-navy bg-white px-4 text-sm font-semibold text-navy hover:bg-slate-50">Track a case without logging in</Link><div className="text-[13px] text-muted">Authorised users only. Access depends on your role.</div>
      {mocksEnabled()&&<div className="border-t border-border pt-3"><p className="text-xs font-semibold text-ink">Demo accounts <span className="font-normal text-muted">(password: password)</span></p><div className="mt-2 grid grid-cols-2 gap-1">{[['Administrator','admin@gasabo.gov.rw'],['Registrar / Clerk','registrar@gasabo.gov.rw'],['Judge','judge@gasabo.gov.rw'],['Advocate','advocate@gasabo.gov.rw']].map(([label,email])=><button key={email} type="button" onClick={()=>{form.setValue('email',email);form.setValue('password','password')}} className="rounded px-2 py-1.5 text-left text-xs text-navy hover:bg-page-bg"><span className="block font-semibold">{label}</span><span className="block break-all text-[10px] text-muted">{email}</span></button>)}</div></div>}
    </Card></div></section>
  </main>;
}
