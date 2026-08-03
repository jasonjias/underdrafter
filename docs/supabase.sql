-- UnderDrafter Supabase schema — run in the SHARED project's SQL editor.
-- The project already has: profiles table + on_auth_user_created trigger
-- (created for the TC product). This adds UD's pieces on top.

-- 1) Per-app approval: the shared project serves two apps, so the single
--    `approved` flag splits. Existing users were approved for the TC app.
alter table public.profiles rename column approved to approved_tc;
alter table public.profiles
  add column approved_ud boolean not null default false;
-- Each backend checks ONLY its own flag from here on:
--   TC engine  -> approved_tc     UnderDrafter -> approved_ud

-- 2) Subscriptions (webhook-written; the webhook uses the service key and
--    is the ONLY writer besides admins).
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
-- (no insert/update policies: service-key writes bypass RLS by design)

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

-- Tier enforcement happens SERVER-SIDE against these tables:
--   template count at map creation (free=1, solo=10, pro=unlimited)
--   fill counters (free ~25/mo, solo ~1000/mo soft cap) — counter table TBD
--   with the fill-counter design (needs: month bucket, no PII).
