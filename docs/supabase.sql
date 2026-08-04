-- UnderDrafter Supabase schema — UD's OWN project (not shared with any
-- other product; decision 2026-08-04). Run once in the SQL editor.

-- 1) Profiles: created automatically on first sign-in. UD is self-serve —
--    everyone lands on the free tier immediately; there is no waitlist.
create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  full_name text,
  created_at timestamptz not null default now()
);
alter table public.profiles enable row level security;
create policy "read own profile" on public.profiles
  for select using (auth.uid() = id);

create function public.handle_new_user() returns trigger as $$
begin
  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, new.raw_user_meta_data->>'full_name');
  return new;
end; $$ language plpgsql security definer;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- 2) Subscriptions: webhook-written via the service key (bypasses RLS);
--    users can read their own row. Tier drives server-side enforcement.
create table public.subscriptions (
  user_id uuid primary key references auth.users(id) on delete cascade,
  stripe_customer_id text unique,
  tier text not null default 'free',        -- 'free' | 'solo' | 'pro'
  status text not null default 'inactive',  -- Stripe subscription status
  period_end timestamptz,
  updated_at timestamptz not null default now()
);
alter table public.subscriptions enable row level security;
create policy "read own subscription" on public.subscriptions
  for select using (auth.uid() = user_id);

-- 3) Maps: the ONLY document-adjacent state UD stores. Maps carry field
--    geometry + names + the source content hash — never filled values.
create table public.maps (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  version integer not null default 1,
  source_hash text not null,                -- sha256:… content-stream pin
  spec jsonb not null,                      -- the portable map JSON
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.maps enable row level security;
create policy "own maps" on public.maps
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create index maps_by_user on public.maps (user_id);

-- 4) Fill counters: per-user per-month usage for soft caps. No document
--    content, no field values — just counts.
create table public.fill_counts (
  user_id uuid not null references auth.users(id) on delete cascade,
  month text not null,                      -- 'YYYY-MM'
  fills integer not null default 0,
  primary key (user_id, month)
);
alter table public.fill_counts enable row level security;
create policy "read own counts" on public.fill_counts
  for select using (auth.uid() = user_id);
-- (writes happen server-side via the service key)

-- Tier limits enforced SERVER-SIDE against these tables:
--   templates (maps rows): free=1, solo=10, pro=unlimited
--   fills/month:           free=25, solo=1000 soft cap, pro=unmetered
