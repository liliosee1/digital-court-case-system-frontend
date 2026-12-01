# DCCS backend (Django + DRF)

API backend for the Digital Court Case Tracking and Scheduling System (Gasabo Primary Court), implementing [docs/API_CONTRACT.md](../docs/API_CONTRACT.md) from the frontend repo.

## Stack

- Django 6.1 + Django REST Framework
- PostgreSQL (via `DATABASE_URL`) — this checkout is wired to a Supabase Postgres instance
- JWT auth (`djangorestframework-simplejwt`), with refresh-token blacklisting on logout
- `django-cors-headers` for the Next.js frontend
- Resend (optional, via `RESEND_API_KEY`) for sending account set-password emails

## Run locally

1. `python -m venv .venv && .venv\Scripts\activate` (already created in this checkout at `.venv`).
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in `DATABASE_URL` (Postgres — Supabase or local) and a real `SECRET_KEY`.
4. `python manage.py migrate`
5. `python manage.py seed_demo_data` — creates roles, demo users, courtrooms, parties, cases and hearings matching the frontend's mock data and demo accounts. **Only run this against a fresh/local database** — the live deployment intentionally has just one administrator account (see [PROJECT_OVERVIEW.md](../PROJECT_OVERVIEW.md#accounts-and-access)); re-running this against it would recreate the other demo accounts.
6. `python manage.py runserver 8000`

Demo logins created by the seed command above (password `password`): `admin@gasabo.gov.rw`, `registrar@gasabo.gov.rw`, `judge@gasabo.gov.rw`, `advocate@gasabo.gov.rw`. These only exist if you've run the seed command on that database.

## Tests

`DATABASE_URL="sqlite:///:memory:" python manage.py test` — overriding `DATABASE_URL` avoids needing `CREATE DATABASE` privileges on a hosted Postgres instance (Supabase's pooled connection doesn't have that on most plans). Covers login, logout/blacklisting, role permissions, case lifecycle (create/assign-judge/status/history) and hearing conflict detection.

## Endpoints

Implements every endpoint in the API contract: `/api/cases/`, `/api/cases/{id}/status/`, `/api/cases/{id}/assign-judge/`, `/api/cases/{id}/history/`, `/api/hearings/`, `/api/parties/`, `/api/courtrooms/`, `/api/users/`, `/api/reports/summary/`, `/api/track/{case_number}/` (public), plus auth endpoints not in the original contract (it predates a real auth flow):

- `POST /api/auth/token/` — login (email + password), rate-limited to 10/min per IP.
- `POST /api/auth/token/refresh/` — exchange a refresh token for a new access token.
- `POST /api/auth/logout/` — blacklists the given refresh token.
- `POST /api/auth/set-password/` — consumes a `{uid, token}` pair (sent by email on account creation) to set a first password.

## Authorization

Every endpoint enforces a role permission (`accounts/permissions.py`) mirroring the frontend's `src/middleware.ts` route table — e.g. only `administrator`/`registrar` can create or update cases, only `administrator` can manage users/courtrooms/reports, everyone with case access can read.

## Account creation and email

`POST /users/` no longer sets a default password. It creates the account with an unusable password, generates a one-time set-password link, and emails it via Resend to `RESEND_FROM_EMAIL` → the new user. If `RESEND_API_KEY` is empty, the email send is skipped (logged as a warning) so account creation still succeeds in dev — set the key in `.env` to actually deliver invite emails.

## Production checklist

Before deploying anywhere public:

- Set `DEBUG=False`, a real `SECRET_KEY`, `ALLOWED_HOSTS` for the real domain, and `CORS_ALLOWED_ORIGINS`/`FRONTEND_URL` for the deployed frontend URL.
- `DEBUG=False` automatically turns on `SECURE_SSL_REDIRECT`, secure cookies and HSTS (see `config/settings.py`).
- Run behind a real WSGI server (gunicorn/uvicorn), not `manage.py runserver`.
- Set `RESEND_API_KEY` so account-invite emails actually send.

## Known integration gaps with the current frontend

1. **User creation field name.** The contract document says `POST /users/` takes `role_id`, but the frontend form actually posts a `role` slug (e.g. `"judge"`) — this backend accepts `role` (a slug, matching what the frontend actually sends) and also returns `role_id` for convenience.
2. **No password-strength UI yet.** The reset-password page enforces a minimum length client- and server-side, but there's no strength meter or breach check.
