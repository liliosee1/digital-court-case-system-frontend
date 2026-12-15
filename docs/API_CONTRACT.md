# DCCS API contract

Base URL is read from `NEXT_PUBLIC_API_URL` (default: `http://localhost:8000/api`). Requests send `Content-Type: application/json` and, when present, `Authorization: Bearer <token>`. List responses use `{ "results": [], "count": 0 }`. Errors should return `{ "detail": "Human readable message" }` with an appropriate HTTP status.

## Endpoints

| Method | Endpoint | Request / query | Response |
| --- | --- | --- | --- |
| GET | `/cases/?search=&status=&type=&judge=&page=` | Optional list filters; page is 1-based | `{results: Case[], count: number}` |
| POST | `/cases/` | Case fields excluding generated id/timestamps; participants may be linked by backend policy | `Case` |
| GET | `/cases/{id}/` | — | `Case` including display fields for judge, parties, courtroom and next hearing |
| PATCH | `/cases/{id}/status/` | `{ "status": CaseStatus, "reason": string }` | Updated `Case`; also creates a `case_history` row |
| POST | `/cases/{id}/assign-judge/` | `{ "assigned_judge_id": number }` | Updated `Case`; also creates a history row |
| GET | `/cases/{id}/history/` | — | `CaseHistory[]` in chronological order |
| GET | `/hearings/?case=&judge=&date_from=&date_to=&status=&page=` | Optional filters | `{results: Hearing[], count: number}` |
| POST | `/hearings/` | `case_id`, `judge_id`, `courtroom_id`, `hearing_date`, `hearing_time`, `status`, `notes`; `reason` required when status is `Adjourned` | `Hearing` |
| GET | `/parties/?search=&page=` | Optional filters | `{results: Party[], count: number}` |
| POST | `/parties/` | Party fields excluding id/created_at | `Party` |
| GET | `/courtrooms/?status=&page=` | Optional filters | `{results: Courtroom[], count: number}` |
| POST | `/courtrooms/` | `name`, `location`, `capacity`, `status` | `Courtroom` |
| GET | `/users/?role=&search=&page=` | Optional filters | `{results: User[], count: number}` |
| POST | `/users/` | `full_name`, `email`, `phone`, `role_id` | `User` |
| GET | `/reports/summary/` | — | `{total_cases, active_cases, hearings_this_week, decided_cases, monthly}` |
| GET | `/track/{case_number}/` | Public; case number URL-encoded | Public case status, judge, courtroom and next hearing fields |

## Database shapes

`users(id, full_name, email, phone, role_id, created_at, updated_at)`; `roles(id, name)`; `parties(id, full_name, party_type, phone, email, address, created_at)`; `cases(id, case_number, case_type, title, description, filing_date, status, assigned_judge_id, created_by, created_at, updated_at)`; `case_participants(id, case_id, party_id)`; `case_history(id, case_id, user_id, action, description, created_at)`; `hearings(id, case_id, judge_id, courtroom_id, hearing_date, hearing_time, status, notes, created_by, created_at, updated_at)`; `courtrooms(id, name, location, capacity, status)`.

`CaseStatus`: `Registered | Assigned | In hearing | Adjourned | Decided`. `HearingStatus`: `Scheduled | Adjourned | Completed`.

## Registration, approval and live-data endpoints

| Method | Endpoint | Access and behavior |
| --- | --- | --- |
| POST | `/auth/register/` | Public; accepts full name, email, phone, requested role (judge/registrar/advocate), password and confirmation. Creates an inactive pending application and returns no token. |
| GET | `/auth/me/` | Authenticated; returns the server identity and role. |
| GET | `/account-applications/?status=pending\|approved\|rejected\|all&search=` | Administrator only; newest first, paginated, with `pending_count`. |
| GET | `/account-applications/{id}/` | Administrator only; application details without password data. |
| POST | `/account-applications/{id}/approve/` | Administrator only; atomically activates a pending user and assigns their requested role. Repeat review returns 409. |
| POST | `/account-applications/{id}/reject/` | Administrator only; keeps the account inactive and role-less, with optional audit reason. Repeat review returns 409. |
| GET | `/lookups/judges/` | Administrator and registrar; active approved judges only. |
| GET | `/lookups/advocates/` | Administrator and registrar; active approved advocates only. |
| GET | `/lookups/parties/` | Administrator and registrar; minimal party data. |
| GET | `/lookups/courtrooms/` | Administrator, registrar and judge; minimal courtroom data. |
| GET | `/lookups/cases/` | Administrator, registrar and judge; non-decided cases for scheduling. |
| GET | `/dashboard/summary/` | Administrator and registrar; live uncached counts, upcoming hearings, recent activity and monthly case totals. The `users` object is administrator-only. |

Field validation responses retain `detail` and expose per-field messages in `errors`. Existing report and tracking endpoints remain available.

The additive account migration adds `approval_status` (default `approved`), `requested_role_id`, `reviewed_by_id`, `reviewed_at` and `rejection_reason`. New self-registered users are pending, inactive, and have no assigned role until approval. The additive case migration adds `cases_case_advocates(case_id,user_id)` for explicitly assigned advocate access.

Dashboard status mapping: **Pending** = `Registered`; **Active** = `Assigned` + `In hearing` + `Adjourned`; **Completed / closed** = `Decided`.
