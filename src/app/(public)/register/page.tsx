'use client';

import Link from 'next/link';
import { useRef, useState } from 'react';
import { useForm, type FieldErrors, type Path } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button, Card, FormField, Input, Select } from '@/components/ui';
import { authService } from '@/lib/api/services/auth';
import { ApiError } from '@/lib/api/client';

const fullNameSchema = z.string().trim().superRefine((value, context) => {
  const allowed = /^[\p{L} .'-]+$/u.test(value) && /\p{L}/u.test(value);
  if (value.length > 0 && !allowed) context.addIssue({ code: z.ZodIssueCode.custom, message: 'Full name must contain letters only. Numbers are not allowed.' });
  if (value.length < 2) context.addIssue({ code: z.ZodIssueCode.too_small, minimum: 2, type: 'string', inclusive: true, message: 'Full name must contain at least 2 characters.' });
  if (value.length > 150) context.addIssue({ code: z.ZodIssueCode.too_big, maximum: 150, type: 'string', inclusive: true, message: 'Full name must contain no more than 150 characters.' });
});

const schema = z.object({
  full_name: fullNameSchema,
  email: z.string().trim().min(1, 'Enter a valid email address.').email('Enter a valid email address.'),
  phone: z.string().trim().refine((value) => /^[0-9]{9,15}$/.test(value.replace(/[ -]/g, '').replace(/^\+/, '')), 'Enter a valid phone number using digits only.'),
  requested_role: z.preprocess((value) => value === '' ? undefined : value,
    z.enum(['judge', 'registrar', 'advocate'], { required_error: 'Select a role.', invalid_type_error: 'Select a role.' })),
  password: z.string().min(8, 'Password must be at least 8 characters.')
    .regex(/\p{L}/u, 'Password must include at least one letter.')
    .regex(/[0-9]/, 'Password must include at least one number.'),
  confirm_password: z.string().min(1, 'Confirm your password.'),
}).refine((value) => value.password === value.confirm_password, {
  path: ['confirm_password'],
  message: 'Passwords do not match.',
});

type FormValues = z.infer<typeof schema>;

function requestErrorMessage(error: unknown, hasFieldErrors: boolean) {
  if (hasFieldErrors) return '';
  if (error instanceof ApiError) {
    if (error.status === 429) return 'Too many attempts. Please wait a minute and try again.';
    if (error.status >= 500) return 'Something went wrong on our side. Please try again.';
    return error.message || 'Unable to submit your application. Please try again.';
  }
  if (error instanceof TypeError) return 'Unable to reach the server. Please check your connection and try again.';
  return 'Unable to reach the server. Please check your connection and try again.';
}

export default function RegisterPage() {
  const [complete, setComplete] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [formError, setFormError] = useState('');
  const [slowMessage, setSlowMessage] = useState(false);
  const slowTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    mode: 'onBlur',
    reValidateMode: 'onChange',
    defaultValues: { full_name: '', email: '', phone: '', password: '', confirm_password: '' },
  });
  const passwordValue = form.watch('password') || '';
  const passwordStrongEnough = passwordValue.length >= 8 && /\p{L}/u.test(passwordValue) && /[0-9]/.test(passwordValue);

  function focusFirstInvalid(errors: FieldErrors<FormValues>) {
    const firstField = Object.keys(errors)[0];
    if (!firstField) return;
    requestAnimationFrame(() => {
      const field = document.querySelector<HTMLElement>(`[name="${firstField}"]`);
      field?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      field?.focus({ preventScroll: true });
    });
  }

  async function submit(values: FormValues) {
    setFormError('');
    setSlowMessage(false);
    slowTimer.current = setTimeout(() => setSlowMessage(true), 1200);
    try {
      await authService.register({
        ...values,
        phone: values.phone.trim().replace(/[ -]/g, '').replace(/^\+/, ''),
      });
      setComplete(true);
    } catch (error) {
      // Do not retain passwords after a server-side submission error.
      form.setValue('password', '', { shouldDirty: false, shouldValidate: false });
      form.setValue('confirm_password', '', { shouldDirty: false, shouldValidate: false });
      const fieldErrors = error instanceof ApiError ? error.errors : {};
      Object.entries(fieldErrors).forEach(([field, messages]) => {
        if (field in values) form.setError(field as Path<FormValues>, { type: 'server', message: messages.join(' ') });
      });
      setFormError(requestErrorMessage(error, Object.keys(fieldErrors).length > 0));
    } finally {
      if (slowTimer.current) clearTimeout(slowTimer.current);
      setSlowMessage(false);
    }
  }

  const errors = form.formState.errors;
  if (complete) {
    return <main className="grid min-h-screen place-items-center bg-page-bg p-5">
      <Card className="w-full max-w-xl !p-6 sm:!p-8">
        <div className="space-y-4" role="status">
          <h1 className="text-xl font-bold">Application submitted</h1>
          <p className="text-sm leading-6 text-muted">Your application has been submitted. Please wait for administrator approval before you sign in.</p>
          <Link href="/login" className="inline-flex min-h-11 items-center justify-center rounded-md bg-navy px-4 text-sm font-semibold text-white hover:bg-navy-active">Back to login</Link>
        </div>
      </Card>
    </main>;
  }

  return <main className="grid min-h-screen place-items-center bg-page-bg p-5">
    <Card className="w-full max-w-2xl !p-6 sm:!p-8">
      <h1 className="mb-1 text-xl font-bold">Request an account</h1>
      <p className="mb-6 text-sm text-muted">Submit your details for administrator review.</p>
      {slowMessage && <p role="status" className="mb-4 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">Please wait, the server is starting.</p>}
      {formError && <p role="alert" className="mb-4 rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-800">{formError}</p>}
      <form onSubmit={form.handleSubmit(submit, focusFirstInvalid)} className="grid gap-4 sm:grid-cols-2">
        <FormField label="Full name" error={errors.full_name?.message} errorId="full-name-error">
          <Input autoComplete="name" aria-invalid={Boolean(errors.full_name)} aria-describedby={errors.full_name ? 'full-name-error' : undefined}
            className={errors.full_name ? 'border-red-600 focus:border-red-600 focus:ring-red-100' : ''}
            onKeyDown={(event) => { if (/\d/.test(event.key)) event.preventDefault(); }} {...form.register('full_name')} />
        </FormField>
        <FormField label="Email address" error={errors.email?.message} errorId="email-address-error">
          <Input type="email" autoComplete="email" aria-invalid={Boolean(errors.email)} aria-describedby={errors.email ? 'email-address-error' : undefined}
            className={errors.email ? 'border-red-600 focus:border-red-600 focus:ring-red-100' : ''} {...form.register('email')} />
        </FormField>
        <FormField label="Phone number" error={errors.phone?.message} errorId="phone-number-error">
          <Input type="tel" autoComplete="tel" aria-invalid={Boolean(errors.phone)} aria-describedby={errors.phone ? 'phone-number-error' : undefined}
            className={errors.phone ? 'border-red-600 focus:border-red-600 focus:ring-red-100' : ''} {...form.register('phone')} />
        </FormField>
        <FormField label="Requested role" error={errors.requested_role?.message} errorId="requested-role-error">
          <Select defaultValue="" aria-invalid={Boolean(errors.requested_role)} aria-describedby={errors.requested_role ? 'requested-role-error' : undefined}
            className={errors.requested_role ? 'border-red-600 focus:border-red-600 focus:ring-red-100' : ''} {...form.register('requested_role')}>
            <option value="">Select a role</option><option value="judge">Judge</option><option value="registrar">Registrar</option><option value="advocate">Advocate</option>
          </Select>
        </FormField>
        <FormField label="Password" error={errors.password?.message} errorId="password-error">
          <Input type={showPassword ? 'text' : 'password'} autoComplete="new-password" aria-invalid={Boolean(errors.password)} aria-describedby="password-hint password-error"
            className={errors.password ? 'border-red-600 focus:border-red-600 focus:ring-red-100' : ''} {...form.register('password')} />
        </FormField>
        <FormField label="Confirm password" error={errors.confirm_password?.message} errorId="confirm-password-error">
          <Input type={showPassword ? 'text' : 'password'} autoComplete="new-password" aria-invalid={Boolean(errors.confirm_password)} aria-describedby={errors.confirm_password ? 'confirm-password-error' : undefined}
            className={errors.confirm_password ? 'border-red-600 focus:border-red-600 focus:ring-red-100' : ''} {...form.register('confirm_password')} />
        </FormField>
        <div className="sm:col-span-2">
          <label className="flex items-center gap-2 text-sm text-muted"><input type="checkbox" checked={showPassword} onChange={(event) => setShowPassword(event.target.checked)} />Show password</label>
          <p id="password-hint" className={`mt-2 text-xs ${passwordStrongEnough ? 'text-green-700' : 'text-muted'}`}>Use at least 8 characters, including a letter and a number.</p>
        </div>
        <div className="flex items-center gap-4 sm:col-span-2">
          <Button disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? 'Submitting...' : 'Submit application'}</Button>
          <Link href="/login" className="text-sm font-semibold text-navy hover:underline">Back to login</Link>
        </div>
      </form>
    </Card>
  </main>;
}
