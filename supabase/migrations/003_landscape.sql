-- Landscape intelligence pipeline: snapshots, baselines, risk history, drift findings and reports.
-- Timestamps are stored as ISO 8601 text to match the backend's SQLAlchemy models.

create table public.landscape_snapshots (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  source text not null,
  captured_at text not null,
  system_count integer not null,
  payload jsonb not null,
  created_at text not null
);
create index on public.landscape_snapshots (user_id, id desc);

create table public.landscape_baselines (
  user_id uuid primary key references auth.users(id) on delete cascade,
  snapshot_id bigint not null references public.landscape_snapshots(id) on delete cascade,
  set_at text not null
);

create table public.risk_history (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  baseline_snapshot_id bigint not null references public.landscape_snapshots(id) on delete cascade,
  current_snapshot_id bigint not null references public.landscape_snapshots(id) on delete cascade,
  overall_score integer not null,
  overall_band text not null,
  summary jsonb not null,
  recommendations jsonb not null,
  graph jsonb not null,
  created_at text not null
);
create index on public.risk_history (user_id, id desc);

create table public.drift_findings (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  run_id bigint not null references public.risk_history(id) on delete cascade,
  finding_id text not null,
  category text not null,
  system_id text not null,
  risk_score integer not null,
  risk_band text not null,
  detail jsonb not null
);
create index on public.drift_findings (run_id);

create table public.landscape_reports (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  run_id bigint not null references public.risk_history(id) on delete cascade,
  format text not null,
  content text not null,
  created_at text not null
);
create index on public.landscape_reports (run_id);

do $$ declare t text; begin
 foreach t in array array['landscape_snapshots','landscape_baselines','risk_history','drift_findings','landscape_reports'] loop
  execute format('alter table public.%I enable row level security', t);
  execute format('create policy %I on public.%I for all using (user_id = auth.uid()) with check (user_id = auth.uid())', t||'_owner', t);
 end loop; end $$;
