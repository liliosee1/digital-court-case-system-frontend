'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button, Card, FormField, Input, Select } from '@/components/ui';
import { authService } from '@/lib/api/services/auth';
import { ApiError } from '@/lib/api/client';

const schema = z.object({
  full_name: z.string().trim().min(2, 'Enter at least 2 characters.').max(150),
  email: z.string().email('Enter a valid email address.'),
  phone: z.string().trim().transform((value) => value.replace(/[ -]/g, '').replace(/^\+/, '')).refine((value) => /^\d{9,15}$/.test(value), 'Enter a phone number with 9 to 15 digits.'),
  requested_role: z.enum(['judge', 'registrar', 'advocate']),
  password: z.string().min(8, 'Use at least 8 characters with a letter and a number.').regex(/[A-Za-z]/, 'Include at least one letter.').regex(/\d/, 'Include at least one number.'),
  confirm_password: z.string(),
}).refine((value) => value.password === value.confirm_password, { path: ['confirm_password'], message: 'Passwords do not match.' });

type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const [complete, setComplete] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const form = useForm<FormValues>({ resolver: zodResolver(schema) });

  async function submit(values: FormValues) {
    setError('');
    try {
      await authService.register(values);
      setComplete(true);
    } catch (err) {
      if (err instanceof ApiError) {
        Object.entries(err.errors).forEach(([field, messages]) => {
          if (field in values) form.setError(field as keyof FormValues, { message: messages[0] });
        });
      }
      setError(err instanceof Error ? err.message : 'Unable to submit your application.');
    }
  }

  return <main className="grid min-h-screen place-items-center bg-page-bg p-5">
    <Card className="w-full max-w-xl !p-6 sm:!p-8">
      {complete ? <div className="space-y-4" role="status">
        <h1 className="text-xl font-bold">Application submitted</h1>
        <p className="text-sm leading-6 text-muted">Your application is awaiting administrator approval. You cannot sign in until it has been approved.</p>
        <Link href="/login" className="inline-flex min-h-10 items-center rounded-md bg-navy px-4 text-sm font-semibold text-white">Back to login</Link>
      </div> : <>
        <h1 className="mb-1 text-xl font-bold">Request an account</h1>
        <p className="mb-6 text-sm text-muted">Submit your details for administrator review.</p>
        <form onSubmit={form.handleSubmit(submit)} className="grid gap-4 sm:grid-cols-2">
          <FormField label="Full name" error={form.formState.errors.full_name?.message}><Input autoComplete="name" {...form.register('full_name')} /></FormField>
          <FormField label="Email address" error={form.formState.errors.email?.message}><Input type="email" autoComplete="email" {...form.register('email')} /></FormField>
          <FormField label="Phone number" error={form.formState.errors.phone?.message}><Input type="tel" autoComplete="tel" {...form.register('phone')} /></FormField>
          <FormField label="Requested role" error={form.formState.errors.requested_role?.message}><Select {...form.register('requested_role')} defaultValue=""><option value="" disabled>Select a role</option><option value="judge">Judge</option><option value="registrar">Registrar</option><option value="advocate">Advocate</option></Select></FormField>
          <FormField label="Password" error={form.formState.errors.password?.message}><Input type={showPassword ? 'text' : 'password'} autoComplete="new-password" {...form.register('password')} /></FormField>
          <FormField label="Confirm password" error={form.formState.errors.confirm_password?.message}><Input type={showPassword ? 'text' : 'password'} autoComplete="new-password" {...form.register('confirm_password')} /></FormField>
          <div className="sm:col-span-2"><label className="flex items-center gap-2 text-sm text-muted"><input type="checkbox" checked={showPassword} onChange={(e) => setShowPassword(e.target.checked)} />Show password</label><p className="mt-2 text-xs text-muted">Use at least 8 characters, including a letter and a number.</p></div>
          {error && <p role="alert" className="sm:col-span-2 text-sm text-red-600">{error}</p>}
          <div className="flex items-center gap-4 sm:col-span-2"><Button disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? 'Submitting…' : 'Submit application'}</Button><Link href="/login" className="text-sm font-semibold text-navy hover:underline">Back to login</Link></div>
        </form>
      </>}
    </Card>
  </main>;
}
