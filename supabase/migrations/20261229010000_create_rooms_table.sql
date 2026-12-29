-- AB#125: Create the physical rooms table.
--
-- Physical rooms of the institution (story 87). The bookings table
-- (AB#124) will reference rooms.id, and the rooms list / status view
-- (AB#127-AB#129) reads room_number, capacity and status from here.
--
-- Apply with the Supabase CLI (`supabase db push`) or by running this file
-- in the Supabase dashboard SQL Editor. The statements are idempotent so
-- re-running the file does not fail.

create extension if not exists pgcrypto;

create table if not exists public.rooms (
    id uuid primary key default gen_random_uuid(),
    -- Human-facing room identifier, e.g. "101". Unique across the campus.
    room_number text not null check (length(trim(room_number)) > 0),
    name text,
    building text,
    floor integer,
    capacity integer not null check (capacity > 0),
    -- Current physical state, shown by the visual status indicator.
    status text not null default 'available'
        check (status in ('available', 'occupied', 'cleaning',
                          'maintenance', 'out_of_service')),
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create unique index if not exists rooms_room_number_unique_idx
    on public.rooms (room_number);

create index if not exists rooms_status_idx
    on public.rooms (status);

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

drop trigger if exists rooms_set_updated_at on public.rooms;

create trigger rooms_set_updated_at
    before update on public.rooms
    for each row
    execute function public.set_updated_at();

-- Row Level Security is on with no public policies: only the backend
-- (service role) can read or write rooms. Policies per role will be added
-- when authorization rules are defined.
alter table public.rooms enable row level security;
