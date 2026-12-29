-- AB#124: Create the bookings (active reservations) table and relations.
--
-- Schema designed in AB#123 (docs/bookings-table-schema.md), based on the
-- acceptance criteria of story 89: the table exists and is connected to
-- the users table (AB#122) and the rooms table (AB#125) via valid
-- foreign keys. Run after those two migrations.
--
-- Apply with the Supabase CLI (`supabase db push`) or by running this file
-- in the Supabase dashboard SQL Editor. The statements are idempotent so
-- re-running the file does not fail.

create extension if not exists pgcrypto;
-- Needed for the overlap exclusion constraint below.
create extension if not exists btree_gist;

create table if not exists public.bookings (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users (id),
    room_id uuid not null references public.rooms (id),
    starts_at timestamptz not null,
    ends_at timestamptz not null check (ends_at > starts_at),
    -- active -> checked_in -> completed, or active -> cancelled /
    -- expired_no_show (no check-in within 10 minutes, auto-released).
    status text not null default 'active'
        check (status in ('active', 'checked_in', 'completed',
                          'cancelled', 'expired_no_show')),
    checked_in_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- No two active bookings may overlap for the same room, even under
-- concurrent requests. Cancelled/expired bookings do not block new ones.
do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conname = 'bookings_no_overlap'
          and conrelid = 'public.bookings'::regclass
    ) then
        alter table public.bookings
            add constraint bookings_no_overlap exclude using gist (
                room_id with =,
                tstzrange(starts_at, ends_at) with &&
            ) where (status in ('active', 'checked_in'));
    end if;
end;
$$;

create index if not exists bookings_user_id_idx
    on public.bookings (user_id);

create index if not exists bookings_room_id_idx
    on public.bookings (room_id);

create index if not exists bookings_starts_at_idx
    on public.bookings (starts_at);

-- Keep updated_at current on every UPDATE. The function already exists
-- from AB#122; create-or-replace keeps this migration self-contained.
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists bookings_set_updated_at on public.bookings;

create trigger bookings_set_updated_at
    before update on public.bookings
    for each row
    execute function public.set_updated_at();

-- Row Level Security is on with no public policies: only the backend
-- (service role) can read or write bookings. Policies per role will be
-- added when authorization rules are defined.
alter table public.bookings enable row level security;
