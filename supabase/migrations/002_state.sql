create table public.erp_state (user_id uuid primary key references auth.users(id) on delete cascade, state jsonb not null, updated_at timestamptz default now());
alter table public.erp_state enable row level security;
create policy erp_state_owner on public.erp_state for all using (user_id = auth.uid()) with check (user_id = auth.uid());

create or replace function public.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
begin insert into public.profiles (id, full_name) values (new.id, new.raw_user_meta_data->>'full_name') on conflict do nothing; return new; end $$;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.handle_new_user();
