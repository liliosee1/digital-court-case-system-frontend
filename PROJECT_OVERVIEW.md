# Project overview — how this system is built and deployed

This document explains the full system end to end: what each piece is, how they fit together, and how to operate it. For day-to-day setup commands, see [README.md](README.md) (frontend) and [backend/README.md](backend/README.md) (backend).

## Architecture

```
┌─────────────────────┐        HTTPS/JSON        ┌──────────────────────┐        SQL (TLS)        ┌──────────────────┐
│  Next.js frontend    │ ───────────────────────► │  Django REST backend │ ───────────────────────► │  Supabase Postgres │
│  (Vercel)             │ ◄─────────────────────── │  (Render, free plan) │ ◄─────────────────────── │  (managed DB)      │
└─────────────────────┘        JWT in header       └──────────────────────┘                          └──────────────────┘
                                                              │
                                                              │ transactional email (HTTP API)
                                                              ▼
                                                        Resend (set-password invite emails)
```

- **Frontend**: Next.js 14 App Router, TypeScript (strict), Tailwind CSS. Deployed on Vercel, auto-deploys from `main`.
- **Backend**: Django 6 + Django REST Framework. Deployed on Render (free web service), auto-deploys from `main` with `rootDir: backend` (see [render.yaml](render.yaml)).
- **Database**: PostgreSQL hosted on Supabase, reached through its connection pooler (PgBouncer, transaction mode).
- **Email**: Resend's HTTP API, used only for the new-account "set your password" invite link.

Both frontend and backend live in this one repository; the backend is self-contained under `backend/` with its own virtualenv, requirements, migrations and tests.

## What the backend implements

The backend was built to match [docs/API_CONTRACT.md](docs/API_CONTRACT.md), the pre-existing contract that shipped with the original frontend-only repo. It adds:

- **Models** for the `accounts`, `parties`, `courtrooms`, `cases`, `hearings` apps matching the contract's documented DB shapes (roles, users, parties, cases, case participants, case history, hearings, courtrooms).
- **Every contract endpoint**: `/api/cases/` (+ `status`, `assign-judge`, `history` sub-actions), `/api/hearings/`, `/api/parties/`, `/api/courtrooms/`, `/api/users/`, `/api/reports/summary/`, and the public `/api/track/{case_number}/`.
- **Business rules ported from the frontend's original mock services**: auto-generated case numbers, case-history logging on every status/judge change, and hearing double-booking prevention (same judge or courtroom, same date/time is rejected).
- **Auth** (not in the original contract, which assumed a token already existed): `/api/auth/token/` (login), `/api/auth/token/refresh/`, `/api/auth/logout/` (blacklists the refresh token), `/api/auth/set-password/` (consumes an emailed invite link to set a first password).
- **Role-based authorization** on every endpoint (`backend/accounts/permissions.py`), mirroring the frontend's own route table in `src/middleware.ts` — e.g. only `administrator`/`registrar` can create or update cases; only `administrator` manages users, courtrooms and reports.
- **Rate limiting** on login and password-reset (10/min per IP) to slow brute-force attempts.
- **Tests**: 12 backend tests covering login, logout/blacklisting, role permission enforcement, the case lifecycle, and hearing conflict detection (`DATABASE_URL="sqlite:///:memory:" python manage.py test`).

## What changed in the frontend

The original frontend was built only against in-memory mocks (`NEXT_PUBLIC_USE_MOCKS=true`). To make it work against the real backend, three gaps were closed:

1. **Login** (`src/app/(public)/login/page.tsx`) now calls `/api/auth/token/` and stores the returned JWT, instead of guessing the role from the email's prefix.
2. **Token lifecycle** (`src/lib/api/client.ts`) — requests now silently refresh an expired access token once via the refresh token, and force a sign-out/redirect to `/login` if that fails too.
3. **Case creation** now sends `participant_ids` (actual party primary keys) instead of display names, matching what the backend expects.

Three pre-existing frontend bugs were also fixed (all in `src/app/(app)/[...segments]/page.tsx`): a hardcoded judge name saved when scheduling a hearing, an "assign judge" dropdown that only ever offered one (mislabeled) judge, and an off-by-one in the "Showing X–Y of Z" pagination text.

A new `/reset-password` page consumes the emailed set-password link.

## Accounts and access

New accounts are **not** created with a default password. When an administrator adds a user (`POST /users/` from the Users screen), the backend:

1. Creates the account with an unusable password (it cannot be logged into yet).
2. Generates a single-use, time-limited token.
3. Emails a "set your password" link to the new user via Resend.

The user follows that link to `/reset-password?uid=...&token=...` and chooses their own password. If `RESEND_API_KEY` isn't configured, the backend logs the link instead of emailing it (useful for local development without an email provider).

**Current state of the live system**: every account except the administrator (`admin@gasabo.gov.rw`) has been removed. Anyone else who needs access must be re-added by the administrator through the Users screen, which triggers the invite-email flow above — there are no other standing accounts or demo passwords on the live deployment.

## Deployment

- **Frontend (Vercel)** — env vars `NEXT_PUBLIC_API_URL` (the Render backend's `/api` URL) and `NEXT_PUBLIC_USE_MOCKS=false` are set on the Vercel project directly; pushing to `main` triggers an automatic rebuild/redeploy.
- **Backend (Render)** — defined by [render.yaml](render.yaml): Python runtime, root directory `backend`, build command installs dependencies and collects static files, start command runs migrations then launches Gunicorn. Secrets (`DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, `RESEND_API_KEY`) are set directly in Render's dashboard/API, never committed to the repo.
- **Database (Supabase)** — a standard managed Postgres instance; the backend connects through Supabase's pooler, which required two non-default Django settings (`CONN_MAX_AGE = 0`, `DISABLE_SERVER_SIDE_CURSORS = True`) because the pooler runs in PgBouncer "transaction" mode.
- Production security settings (HTTPS redirect, secure cookies, HSTS) switch on automatically whenever `DEBUG=False` — see `backend/config/settings.py`.

## Secrets

No real secret is committed anywhere in this repository. `backend/.env` and `.env.local` are both git-ignored; only `.env.example` files (placeholders only) are tracked. Database password, API keys and the Django `SECRET_KEY` live solely in Render's and Vercel's own environment variable stores.

## Why not Auth0?

JWT authentication, role permissions, rate limiting, and an email-based password-reset flow were all built directly on Django/DRF rather than an external identity provider. Auth0 would mainly earn its cost if the project needed social login, SSO, or MFA — none of which were requested — and would also mean migrating the already-working account system to a third-party service for no functional gain.
