# Registration, approvals and real-data wiring report

## Implementation summary

- `backend/accounts/`: added the additive approval fields and migration, public registration, login status responses, `/auth/me/`, administrator application review, and restricted lookup endpoints. The existing Users API includes a read-only approval status.
- `backend/cases/`: added the additive advocate relation and migration, advocate and judge queryset restrictions, `mine=true`, judge ID filtering, party detail output, case edit history, and collision-resistant case number creation.
- `backend/hearings/`: judges now see only their own hearings, advocates see hearings for linked cases, and scheduling/assignment serializers accept only active approved judges.
- `backend/reports/`: added the administrator/registrar dashboard summary with database counts, recent activity, future scheduled hearings, zero-filled monthly counts, administrator-only user metrics, and `Cache-Control: no-store`. The legacy report endpoint remains available and its monthly series is newest-first with zero months included.
- `src/app/(public)/register/` and login: added self-registration, form errors, password visibility, approval messaging, login reconciliation with `/auth/me/`, and account request links.
- `src/app/(app)/account-approvals/`: added application review, status filters, detail panel, confirmation, rejection reason and pagination.
- `src/app/(app)/[...segments]/page.tsx`: removed direct mock imports, wired case/hearing forms to lookup endpoints, real dashboard data, ID-based judge filtering, server pagination, case edit, and actual party types.
- `src/lib/api/`: mock mode is enabled only by exact `NEXT_PUBLIC_USE_MOCKS=true`; services now cover applications, dashboard and lookups. Requests disable caching and preserve field errors.
- `src/middleware.ts`, `src/lib/nav.ts`, `Sidebar.tsx`, `RoleGuard.tsx`: added registration and administrator approvals routing, approval badge, and UI role checks.
- `docs/API_CONTRACT.md`, `PROJECT_OVERVIEW.md`, `README.md`, `.env.example`: documented the new flow, live-data default, migration behavior and endpoints. No backend or deployment environment variable was added.

## Schema and SQL migration review

The migration check returned `No changes detected`. `sqlmigrate` was run with the repository's SQLite in-memory configuration. The output below is therefore SQLite SQL; Render's database is PostgreSQL and will use PostgreSQL-specific `ALTER TABLE` statements for the same additive operations. Existing user rows are copied with `approval_status='approved'` by the migration.

### `accounts.0002_user_approval`

```sql
BEGIN;
--
-- Add field approval_status to user
--
CREATE TABLE "new__accounts_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "approval_status" varchar(10) NOT NULL, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "full_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL UNIQUE, "phone" varchar(30) NOT NULL, "is_active" bool NOT NULL, "is_staff" bool NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "role_id" bigint NULL REFERENCES "accounts_role" ("id") DEFERRABLE INITIALLY DEFERRED);
INSERT INTO "new__accounts_user" ("id", "password", "last_login", "is_superuser", "full_name", "email", "phone", "is_active", "is_staff", "created_at", "updated_at", "role_id", "approval_status") SELECT "id", "password", "last_login", "is_superuser", "full_name", "email", "phone", "is_active", "is_staff", "created_at", "updated_at", "role_id", 'approved' FROM "accounts_user";
DROP TABLE "accounts_user";
ALTER TABLE "new__accounts_user" RENAME TO "accounts_user";
CREATE INDEX "accounts_user_approval_status_0670d9cc" ON "accounts_user" ("approval_status");
CREATE INDEX "accounts_user_role_id_a6dd19b0" ON "accounts_user" ("role_id");
--
-- Add field requested_role to user
--
ALTER TABLE "accounts_user" ADD COLUMN "requested_role_id" bigint NULL REFERENCES "accounts_role" ("id") DEFERRABLE INITIALLY DEFERRED;
--
-- Add field reviewed_by to user
--
ALTER TABLE "accounts_user" ADD COLUMN "reviewed_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED;
--
-- Add field reviewed_at to user
--
ALTER TABLE "accounts_user" ADD COLUMN "reviewed_at" datetime NULL;
--
-- Add field rejection_reason to user
--
CREATE TABLE "new__accounts_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "full_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL UNIQUE, "phone" varchar(30) NOT NULL, "is_active" bool NOT NULL, "is_staff" bool NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "role_id" bigint NULL REFERENCES "accounts_role" ("id") DEFERRABLE INITIALLY DEFERRED, "approval_status" varchar(10) NOT NULL, "requested_role_id" bigint NULL REFERENCES "accounts_role" ("id") DEFERRABLE INITIALLY DEFERRED, "reviewed_at" datetime NULL, "rejection_reason" varchar(500) NOT NULL, "reviewed_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);
INSERT INTO "new__accounts_user" ("id", "password", "last_login", "is_superuser", "full_name", "email", "phone", "is_active", "is_staff", "created_at", "updated_at", "role_id", "approval_status", "requested_role_id", "reviewed_by_id", "reviewed_at", "rejection_reason") SELECT "id", "password", "last_login", "is_superuser", "full_name", "email", "phone", "is_active", "is_staff", "created_at", "updated_at", "role_id", "approval_status", "requested_role_id", "reviewed_by_id", "reviewed_at", '' FROM "accounts_user";
DROP TABLE "accounts_user";
ALTER TABLE "new__accounts_user" RENAME TO "accounts_user";
CREATE INDEX "accounts_user_role_id_a6dd19b0" ON "accounts_user" ("role_id");
CREATE INDEX "accounts_user_approval_status_0670d9cc" ON "accounts_user" ("approval_status");
CREATE INDEX "accounts_user_requested_role_id_019e58ea" ON "accounts_user" ("requested_role_id");
CREATE INDEX "accounts_user_reviewed_by_id_88729a32" ON "accounts_user" ("reviewed_by_id");
COMMIT;
```

This output is the complete SQLite `sqlmigrate` output for the accounts migration; the copies preserve original user columns and apply `approved` and empty rejection reason to existing records.

### `cases.0002_case_advocates`

```sql
BEGIN;
--
-- Add field advocates to case
--
CREATE TABLE "cases_case_advocates" (
  "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
  "case_id" bigint NOT NULL REFERENCES "cases_case" ("id") DEFERRABLE INITIALLY DEFERRED,
  "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE UNIQUE INDEX "cases_case_advocates_case_id_user_id_399bffdc_uniq"
  ON "cases_case_advocates" ("case_id", "user_id");
CREATE INDEX "cases_case_advocates_case_id_4ceddd70" ON "cases_case_advocates" ("case_id");
CREATE INDEX "cases_case_advocates_user_id_181022a5" ON "cases_case_advocates" ("user_id");
COMMIT;
```

## Dashboard status mapping

- **Pending** = `Registered`
- **Active** = `Assigned` + `In hearing` + `Adjourned`
- **Completed / closed** = `Decided`

## Deploy steps

1. Review this branch and its migration diff; do not run these migrations against Supabase from a local environment.
2. Push the feature branch and merge it through the repository's normal review process when approved.
3. Render's configured start command runs `python manage.py migrate` before Gunicorn starts. Verify both migrations complete in the Render deploy logs.
4. Vercel deploys the merged frontend from `main`. The app now defaults to the real API when `NEXT_PUBLIC_USE_MOCKS` is missing; retain `NEXT_PUBLIC_USE_MOCKS=false` in production if desired for clarity.
5. Check the public registration flow and administrator approval flow with test accounts after deployment. No live database, Render service or Vercel project was accessed during this implementation.

## Supabase dashboard cross-check queries

```sql
select status, count(*) from cases_case group by status order by status;

select count(*) as total_cases from cases_case;

select count(*) as cases_with_judge
from cases_case where assigned_judge_id is not null;

select count(*) as upcoming_scheduled_hearings
from hearings_hearing
where hearing_date >= current_date and status = 'Scheduled';

select count(*) as hearings_this_week
from hearings_hearing
where hearing_date between current_date and current_date + interval '7 days'
  and status = 'Scheduled';

select r.name, count(*)
from accounts_user u
left join accounts_role r on r.id = u.role_id
where u.approval_status = 'approved'
group by r.name order by r.name;

select count(*) as pending_applications
from accounts_user
where requested_role_id is not null and approval_status = 'pending';
```

## Verification and QA

`makemigrations --check --dry-run` reported `No changes detected`. The in-memory SQLite backend suite passed: **38 tests, OK**. Frontend `npm run lint`, `npx tsc --noEmit` and `npm run build` all passed; lint reported no warnings. `rg -n "mocks/data" src/app src/components` returned no imports. No browser-based QA against production was performed.

Manual QA checklist for the deployed environment:

- Register a judge, registrar or advocate and confirm the pending success message.
- Confirm a pending user cannot sign in, including through token refresh.
- Sign in as administrator, approve an application, and verify the user can sign in with the approved role and lands on that role's home page.
- Reject another application; verify the rejected user cannot sign in and its email remains reserved.
- Confirm a registrar cannot access `/account-approvals` and a direct non-admin API approval call returns 403.
- Create a case, schedule a hearing and approve an application; confirm the dashboard counts refresh after returning to the dashboard or refocusing its tab.
- Verify advocate case and hearing screens show only linked records, and clearly show an empty state when none are linked.

## Decisions and limits

- Advocates are linked through the additive `Case.advocates` many-to-many relation. Approved advocates are selectable on the administrator/registrar case edit screen; unlinked advocates get an empty result set.
- The reason-for-adjournment field remains validation-only because the existing Hearing model has no storage field, as requested.
- Administrator-created users continue to receive the existing invite flow and remain approved by default.
- Approval/rejection email notifications were not added; they were optional and are not needed to complete the approval action.
- Judge hearing lists are restricted to hearings assigned to the authenticated judge, matching the existing judge-specific schedule flow.
- I did not inspect or alter Supabase data. SQL checks above are for an operator to run in the Supabase SQL editor.
- I did not run `makemigrations`, `sqlmigrate` or tests against the production database. All Django checks/tests were configured to SQLite memory.
- Out of scope: `SetPasswordView` still applies only a minimum length check to invited-user passwords; registration uses the stricter Django validators. The unused `Topbar.tsx` component still contains demo-user switching, but it is not mounted by the current `AppShell`. The Reports export button remains a placeholder notice rather than a file export.
