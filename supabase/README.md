# Supabase setup (reusable in any project)

This folder holds everything needed to create the ERP Doctor database and sign-in account in a
Supabase project, including one you use from another app.

## Files

- `setup.sql`: complete schema (profiles, erp_state, audit and incident tables) with row-level
  security and a trigger that creates a profile for each new sign-up. Re-runnable.
- `migrations/`: the same schema split into ordered migrations for the Supabase CLI. Use either
  these or `setup.sql`, not both on the same project.
- `../scripts/create-demo-user.mjs`: creates the shared demo account through the Admin API.

## Steps

1. Create a Supabase project (or open an existing one).
2. In the dashboard, open SQL Editor, paste `setup.sql`, and run it.
3. In Authentication > Providers, keep Email enabled.
4. In Authentication > URL Configuration, set Site URL and add your app URL to the redirect list
   (for example `https://your-app.vercel.app` and `http://localhost:5173`).
5. Create the demo account from your machine:

   ```bash
   SUPABASE_URL=https://<project>.supabase.co \
   SUPABASE_SERVICE_ROLE_KEY=<service-role-key> \
   node scripts/create-demo-user.mjs
   ```

   This creates `requester@example.com` with password `Demo@2027`, already email-verified.
   Override with `DEMO_EMAIL`, `DEMO_PASSWORD`, or `DEMO_NAME` if needed.

## Using it from another project

Set these in the other app's environment (never commit the service-role key):

- `SUPABASE_URL`: the project URL.
- `SUPABASE_ANON_KEY` (or the publishable key): safe for browser code.
- `SUPABASE_SERVICE_ROLE_KEY`: server-side only, for admin tasks like the script above.
- For the API in this repo: `DATABASE_URL` (Supabase connection pooler string) and the JWKS URL
  `<SUPABASE_URL>/auth/v1/.well-known/jwks.json`.

## Security notes

- `Demo@2027` is a shared, guessable password. Use it for demos and development only, and rotate
  or delete the account before any real users arrive.
- Row-level security is enabled on every table. The API connects with the database string and
  scopes each query to the verified user ID, so keep those checks in place when reusing the schema.
