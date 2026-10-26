# IMEDPLACENEX Flow: Architecture

## 1. System architecture

```
React (Vite + TS + Tailwind)
        | Axios (JWT in Authorization header)
Flask REST API  (/api/...)
        |  routes -> services -> database
Business logic (services/) + AI modules (ai/)
        |
MongoDB Atlas (PyMongo)      Cloudinary (resumes)      Gemini API      SMTP
```

The frontend never talks to MongoDB, Cloudinary secrets, Gemini or SMTP. Everything goes through Flask.

## 2. Backend layering (easy to explain in viva)

| Layer | Folder | Responsibility |
|---|---|---|
| Routes | `app/routes/` | Read and validate HTTP input, coordinate database work, return JSON |
| Services | `app/services/` | Reusable business rules; deterministic drive eligibility is in `eligibility.py` |
| AI | `app/ai/` | Resume parsing, embeddings, LLM calls |
| Middleware | `app/middleware/` | JWT check, role check (`@student_required`, `@admin_required`) |
| Utils | `app/utils/` | Validators, response helpers, ObjectId serialisation |
| Config | `app/config.py`, `app/db.py` | Env variables and the reusable Mongo connection |

Eligibility is kept separate from HTTP code and reused by drive listing, application submission and matching. The remaining CRUD workflows are still close to their route handlers to keep this academic implementation easy to follow; split them into services as the project grows.

Standard JSON response: `{ "success": true, "data": {...} }` or `{ "success": false, "error": "message" }`.

## 3. Frontend structure

`api/` Axios instance and one file per module; `context/` AuthContext; `routes/` ProtectedRoute with role check; `components/ui` reusable Button/Card/Table/Input; `components/layout` Navbar, Sidebar; `pages/{public,student,admin}`; `types/` shared TypeScript interfaces.

## 4. Roles and route protection

- `student`: `/student/*` pages and `/api/student/*`
- `admin` (TPO): `/admin/*` pages and `/api/admin/*`
- Public: landing, register, login

Enforced twice: React `ProtectedRoute` (UX) and Flask decorators (real security).

## 5. Database design (MongoDB)

| Collection | Key fields |
|---|---|
| `users` | email (unique), password_hash, role, is_active, created_at |
| `students` | user_id, name, enrollment_no, department, cgpa, graduation_year, backlogs, skills[], projects[], interests[], linkedin, github, phone, placement_status, current_resume_id |
| `companies` | name, location, website, description |
| `placement_drives` | company_id, created_by, job_role, description, package_lpa, eligibility{min_cgpa, departments[], graduation_year, max_backlogs, required_skills[]}, deadline, drive_date, status (draft/open/closed/completed) |
| `applications` | student_id, drive_id, status (applied/shortlisted/rejected/selected), applied_at, current_round_id |
| `placement_rounds` | drive_id, name, type, order, date, mode, status |
| `round_results` | round_id, drive_id, student_id, result, score, remarks, published |
| `resumes` | student_id, file_url, public_id, filename, extracted_text, uploaded_at, is_current |
| `notifications` | user_id, title, message, type, is_read, created_at |
| `placement_history` | student_id, drive_id, company_id, job_role, package_lpa, placement_year |
| `ai_analysis` | student_id, type (resume/match/skill_gap/career), source_ref, result, created_at |
| `interview_sessions` | student_id, job_role, qa[{question, answer, feedback, score}], created_at |

Indexes: `users.email` unique; `applications(student_id, drive_id)` unique (blocks duplicate applications); `notifications(user_id, is_read)`; `round_results(round_id, student_id)` unique.

## 6. Suggested changes to your plan

These are recommendations; nothing has been changed without your agreement.

1. **Drop the separate `admins` collection.** Admins only need login data, so `users` with `role="admin"` is enough. Create the first admin with a seed script (never through public registration).
2. **Split `users` (login) from `students` (profile).** Your prompt already lists both; keep `students.user_id` as the link.
3. **The ER diagram lacks fields eligibility needs.** Add to students: `graduation_year`, `backlogs`, `projects`, `interests`. Store drive eligibility as a structured object (see above), not a single `eligibility` string.
4. **Remove `linkedin` from PLACEMENT_HISTORY.** It duplicates STUDENT. The ER diagram also has no entity for AI data; `ai_analysis` and `interview_sessions` cover it.
5. **`current_round` on APPLICATION is derivable** from rounds/results. Store only `current_round_id` (a reference).
6. **Add `published` to `round_results`.** Your flow has "Enter Results then Publish Results", so students must not see unpublished ones.
7. **Create `placement_history` automatically** when an application is marked `selected`, instead of manual entry (admin can still edit).
8. **Sentence Transformers is heavy** (PyTorch, roughly 1GB or more). Free hosting tiers (512MB RAM) often cannot run it. Plan: use `all-MiniLM-L6-v2` locally, and for deployment either use a paid tier or switch matching to Gemini embeddings behind the same `ai/matching.py` function.
9. **Pick one LLM provider: Gemini.** Supporting both Gemini and OpenAI doubles the code. The provider stays behind one `ai/llm.py` wrapper so it can be swapped later.
10. **Move email to Phase 14 as optional-safe.** In-app notifications must work without SMTP; email is added on top and failures must not break the request.
11. **Add pagination and rate limiting for AI endpoints** (Flask-Limiter in Phase 25) to protect API cost.
12. **Phase order tweak:** build Student and Admin auth (Phase 5) with a seed admin first, so Phases 6 to 8 can be tested with real logins. Otherwise your order is fine.

## 7. Phase status

| Phase | Status |
|---|---|
| 1–4 Setup, React shell, Flask, MongoDB connection | Complete |
| 5 Authentication and JWT | Implemented; requires configured JWT secret and installed backend dependencies |
| 6 Student module | Core registration, profile and student views implemented |
| 7 TPO module | Admin role and dashboards implemented; bootstrap via `backend/scripts/create_admin.py` |
| 8 Company management | Create, list, edit and guarded delete implemented |
| 9–14 Drives, eligibility, applications, rounds, results and in-app notifications | Main workflows implemented |
| 15–16 Resume upload and text extraction | Private Cloudinary storage when configured; local development fallback; PDF text extraction implemented |
| 17–22 AI features | Local NLP and matching fallback; optional Gemini for resume guidance, careers, interview questions/feedback and assistant |
| 23 Analytics | Basic counts implemented |
| 24 Testing | DB/readiness, eligibility, Gemini adapter, local storage, quota and SMTP fallback tests |
| 25 Security review | Role-checked APIs, JWT, password hashing, private resume access, upload limits, request limits and per-student Gemini quotas |
| 26 Deployment | Docker Compose production configuration added; deployment to a public host still needs user infrastructure and credentials |
| 27 Documentation | Setup and architecture docs updated |

### Current implementation notes

- Student registration is public; admin registration is deliberately disabled. Create the first TPO account from private shell variables with `python scripts/create_admin.py`.
- Login uses bcrypt password hashes and signed JWTs. Every protected endpoint checks the database user role; the frontend route guard is only a usability layer.
- Resume PDFs use authenticated Cloudinary raw assets when all Cloudinary values are configured; otherwise they are stored under `backend/uploads/` for local development. Both paths are served only to the owning student and enforce the configured upload cap.
- Gemini calls use the backend API key, a configurable model, short timeouts, per-student daily quota, and local fallback when unavailable. Resume text and student answers are sent only on the corresponding AI request; the student UI discloses this. Recommendations are guidance, not hiring decisions.
- In-app notifications always persist. SMTP delivery runs only when configured and failures do not undo the notification.
- Flask-Limiter applies a default per-IP request limit. Docker Compose uses Redis for shared rate-limit counters; local setup uses in-memory counters.
- `docker-compose.yml` builds the Flask/Gunicorn API and React/Nginx frontend, includes Redis, persists local resumes, and checks API health. Configure a real host, TLS termination, Atlas network access and external service credentials before public deployment.
- MongoDB unique indexes prevent duplicate emails, enrollment numbers, applications and round results. The indexes are initialized on the first placement API request, not on the health endpoint.
