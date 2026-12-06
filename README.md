# ERP Doctor: from enterprise incident to verified resolution
Status: backend, frontend, schema and CI are written; see "Update" below. Untested end to end.
Run: `cd backend && pip install -r requirements.txt && pytest -q && uvicorn main:app --reload`
Supabase: run `supabase/migrations/001_init.sql` in the SQL editor; copy URL, JWKS URL (`<project>/auth/v1/.well-known/jwks.json`) and issuer (`<project>/auth/v1`) into backend env on Railway. Anon key goes only in the Vercel frontend env. Never use the service-role key in the frontend.
Free tiers have usage limits and can pause idle projects; check current Supabase, Vercel and Railway terms.

## Update: full-stack layout
- `frontend/`: React + TS + Vite + Tailwind v4, Supabase email auth (register, login, verification email, reset, persistent session), all app tabs. Put the three `VITE_` vars in `frontend/.env` (local) or Vercel project settings.
- Persistence: set `DATABASE_URL` (format `postgresql+psycopg://...`, Supabase connection string) and run both migrations. The API connects directly, so it bypasses RLS and scopes every query by the verified JWT subject; RLS still protects direct client access.
- Pipeline: `.github/workflows/ci.yml` runs backend pytest and the frontend build on each push. Vercel root dir `frontend`, Railway root dir `backend`.
- Supabase dashboard: Authentication > URL Configuration, add your Vercel URL as Site URL and redirect.

## Optional BYOK AI explanations
Settings and Profile tabs let a user save a provider, model and API key (Groq, OpenRouter, Gemini, Mistral, Cerebras; OpenAI-compatible endpoints, fixed allow-list in `backend/ai.py`). The key lives in the browser's localStorage and is forwarded per request; the API never stores or logs it. AI output is advisory: root cause, fixes, approval and verification remain deterministic. Anyone with script access to the page (e.g. via an XSS bug) could read the key, so use a restricted, low-limit key.

## Known constraints
- Token check supports Supabase projects that sign JWTs with asymmetric keys (ES256/RS256, JWKS). Legacy HS256-only projects have no JWKS; rotate to asymmetric signing keys in Supabase.
- Password reset: the email link returns to the app, which shows a "Set a new password" form.
- Supabase email links require your deployed URL in Authentication > URL Configuration.

## Deployment troubleshooting
- Run `cd backend && python check_env.py` with your production env vars. It checks Supabase keys, CORS variable and database/table.
- Backend vars: only `SUPABASE_URL`, `DATABASE_URL`, `FRONTEND_URL`, `ENVIRONMENT=production` are strictly needed; JWKS URL and issuer default from `SUPABASE_URL`.
- Use the Supabase **pooler** connection string (Connect > Transaction/Session pooler) on Railway; the direct host can be IPv6-only. The app already disables prepared statements for the pooler.
- Vercel reads `VITE_` variables at build time: set them, then redeploy. `FRONTEND_URL` on Railway must equal your Vercel URL exactly (no trailing path).
- 401 "Invalid or expired token": wrong project URL or legacy HS256 signing. 503 "Database unavailable": check `DATABASE_URL`. "Cannot reach the API" in the browser: wrong `VITE_API_BASE_URL` or CORS mismatch.
- State saves last-write-wins per user; stored logs are capped (200) and audit (500).
