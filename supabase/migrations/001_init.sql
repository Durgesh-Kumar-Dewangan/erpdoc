create extension if not exists pgcrypto;
create table public.profiles (id uuid primary key references auth.users(id) on delete cascade, full_name text, created_at timestamptz default now());
alter table public.profiles enable row level security;
create policy profiles_owner on public.profiles for all using (id = auth.uid()) with check (id = auth.uid());
do $$ declare t text; begin
 foreach t in array array['erp_environments','erp_services','erp_records','incidents','system_logs','configurations','dependencies','investigations','root_cause_findings','remediations','approvals','verification_results','audit_events'] loop
  execute format('create table public.%I (id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade, incident_id uuid, kind text, data jsonb not null default ''{}'', created_at timestamptz default now())', t);
  execute format('create index on public.%I (user_id, created_at desc)', t);
  execute format('alter table public.%I enable row level security', t);
  execute format('create policy %I on public.%I for all using (user_id = auth.uid()) with check (user_id = auth.uid())', t||'_owner', t);
 end loop; end $$;
