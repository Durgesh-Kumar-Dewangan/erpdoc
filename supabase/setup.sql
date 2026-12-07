-- ERP Doctor: complete, re-runnable Supabase schema.
-- Equivalent to migrations/001_init.sql and migrations/002_state.sql, written so it
-- can be run in any Supabase project's SQL editor, more than once, without errors.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  created_at timestamptz default now()
);
alter table public.profiles enable row level security;
drop policy if exists profiles_owner on public.profiles;
create policy profiles_owner on public.profiles for all using (id = auth.uid()) with check (id = auth.uid());

create table if not exists public.erp_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  state jsonb not null,
  updated_at timestamptz default now()
);
alter table public.erp_state enable row level security;
drop policy if exists erp_state_owner on public.erp_state;
create policy erp_state_owner on public.erp_state for all using (user_id = auth.uid()) with check (user_id = auth.uid());

do $$
declare t text;
begin
  foreach t in array array['erp_environments','erp_services','erp_records','incidents','system_logs','configurations','dependencies','investigations','root_cause_findings','remediations','approvals','verification_results','audit_events'] loop
    execute format('create table if not exists public.%I (id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade, incident_id uuid, kind text, data jsonb not null default ''{}'', created_at timestamptz default now())', t);
    execute format('create index if not exists %I on public.%I (user_id, created_at desc)', t || '_user_created_idx', t);
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', t || '_owner', t);
    execute format('create policy %I on public.%I for all using (user_id = auth.uid()) with check (user_id = auth.uid())', t || '_owner', t);
  end loop;
end $$;

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, full_name)
  values (new.id, new.raw_user_meta_data->>'full_name')
  on conflict do nothing;
  return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();
