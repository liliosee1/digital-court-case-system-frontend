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

const schema = z.object({
  email: z.string().trim().min(1, 'Enter your email.').email('Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
});
type Values = z.infer<typeof schema>;

function roleFromEmail(email:string):Role { return email.startsWith('admin')?'administrator':email.startsWith('judge')?'judge':email.startsWith('advocate')?'advocate':'registrar'; }
function homeFor(role:Role) { return role==='judge'?'/my-cases':role==='advocate'?'/authorised-cases':'/dashboard'; }

function loginErrorMessage(error:unknown) {
  if (error instanceof ApiError) {
    if (error.code === 'account_pending') return 'Your account is awaiting administrator approval.';
    if (error.code === 'account_rejected') return 'Your account application was not approved. Please contact the court administrator.';
    if (error.status === 401) return 'Incorrect email or password.';
    if (error.status === 429) return 'Too many attempts. Please wait a minute and try again.';
    if (error.status >= 500) return 'Something went wrong on our side. Please try again.';
    return error.message;
  }
  return 'Unable to reach the server. Please check your connection and try again.';
}

export default function LoginPage() {
  const form=useForm<Values>({resolver:zodResolver(schema),mode:'onBlur',reValidateMode:'onChange',defaultValues:{email:'',password:''}});
  const [loginError,setLoginError]=useState('');
  const [slowMessage,setSlowMessage]=useState(false);
  const [showPassword,setShowPassword]=useState(false);
  useEffect(()=>{
    if(mocksEnabled()||!localStorage.getItem('dccs_token'))return;
    authService.me().then(me=>{const access=localStorage.getItem('dccs_token');const refresh=localStorage.getItem('dccs_refresh');if(access&&refresh){setSession(me.role,{access,refresh});window.location.replace(homeFor(me.role))}}).catch(()=>clearSession());
  },[]);

  async function onSubmit(values:Values) {
    setLoginError('');
    if(mocksEnabled()){const role=roleFromEmail(values.email);setDemoSession(role);window.location.assign(homeFor(role));return;}
    setSlowMessage(false);
    const slowTimer=setTimeout(()=>setSlowMessage(true),1200);
    try {
      const {access,refresh}=await authService.login(values.email,values.password);
      localStorage.setItem('dccs_token',access);
      localStorage.setItem('dccs_refresh',refresh);
      const me=await authService.me();
      setSession(me.role,{access,refresh});
      window.location.assign(homeFor(me.role));
    } catch(error) {
      localStorage.removeItem('dccs_token');
      localStorage.removeItem('dccs_refresh');
      form.setValue('password','',{shouldValidate:false});
      setLoginError(loginErrorMessage(error));
    } finally {
      clearTimeout(slowTimer);
      setSlowMessage(false);
    }
  }

  const errors=form.formState.errors;
  const emailField=form.register('email');
  const passwordField=form.register('password');
  return <main className="grid min-h-screen bg-page-bg lg:grid-cols-2">
    <section className="flex min-h-[390px] flex-col justify-between bg-navy p-8 text-white sm:p-12 lg:min-h-screen lg:p-16">
      <div className="flex items-center gap-3.5"><FlagMark className="!h-10 !w-14"/><b className="text-[15px] leading-[1.3]">Republic of Rwanda<br/>Judiciary · Gasabo Primary Court</b></div>
      <div className="my-10 max-w-[510px]"><h1 className="text-[28px] font-bold leading-[1.18] sm:text-[36px]">Digital Court Case Tracking and Scheduling System</h1><p className="mt-5 max-w-[460px] text-base leading-6 text-[#C9D6E8]">Find a case, its current status and its assigned judge in one place.</p></div>
      <div className="h-1.5 bg-[linear-gradient(90deg,#00A1DE_50%,#FAD201_50%_75%,#20603D_75%)]"/>
    </section>
    <section className="flex items-center justify-center p-5 sm:p-12">
      <div className="w-full max-w-[420px]">
        <Card className="flex flex-col gap-[18px] !p-6 sm:!p-8">
          <div><h2 className="text-[20px] font-bold">Sign in</h2><p className="mt-1 text-sm text-muted">Access court cases and schedules with your account.</p></div>
          {slowMessage&&<p role="status" className="rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">Please wait, the server is starting.</p>}
          {loginError&&<p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-800">{loginError}</p>}
          <form onSubmit={form.handleSubmit(onSubmit)} className="grid gap-[18px]">
            <FormField label="Email" error={errors.email?.message} errorId="login-email-error">
              <Input type="email" autoComplete="username" placeholder="Email address" aria-invalid={Boolean(errors.email)} aria-describedby={errors.email?'login-email-error':undefined}
                className={errors.email?'border-red-600 focus:border-red-600 focus:ring-red-100':''} {...emailField} onChange={event=>{emailField.onChange(event);setLoginError('')}} />
            </FormField>
            <FormField label="Password" error={errors.password?.message} errorId="login-password-error">
              <div className="relative"><Input type={showPassword?'text':'password'} autoComplete="current-password" placeholder="Password" aria-invalid={Boolean(errors.password)} aria-describedby={errors.password?'login-password-error':undefined}
                className={`pr-20 ${errors.password?'border-red-600 focus:border-red-600 focus:ring-red-100':''}`} {...passwordField} onChange={event=>{passwordField.onChange(event);setLoginError('')}} /><button type="button" className="absolute inset-y-0 right-3 text-xs font-semibold text-navy" onClick={()=>setShowPassword(value=>!value)}>{showPassword?'Hide':'Show'}</button></div>
            </FormField>
            <Button type="submit" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting?'Submitting...':'Log in'}</Button>
          </form>
          <div className="rounded-md border border-border bg-page-bg p-3 text-center text-sm">
            <span className="text-muted">Need an account? </span><Link href="/register" className="font-semibold text-navy underline underline-offset-2 hover:text-navy-active">Request an account</Link>
          </div>
          <hr className="w-full border-0 border-t border-border"/>
          <Link href="/track" className="flex min-h-11 items-center justify-center rounded-md border border-navy bg-white px-4 text-sm font-semibold text-navy hover:bg-slate-50">Track a case without logging in</Link>
        </Card>
      </div>
    </section>
  </main>;
}
