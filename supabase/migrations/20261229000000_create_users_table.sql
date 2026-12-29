-- AB#122: Create the users table.
--
-- Schema designed in AB#121 (docs/users-table-schema.md), based on the
-- acceptance criteria of story 86 and the UML actors (Client, Manager,
-- Cleaner, SystemAdmin).
--
-- Apply with the Supabase CLI (`supabase db push`) or by running this file
-- in the Supabase dashboard SQL Editor. The statements are idempotent so
-- re-running the file does not fail.

create extension if not exists pgcrypto;

create table if not exists public.users (
    id uuid primary key default gen_random_uuid(),
    full_name text not null check (length(trim(full_name)) > 0),
    email text not null check (position('@' in email) > 1),
    phone text,
    -- Hash only (bcrypt/argon2 from the backend), never a plain password.
    password_hash text not null,
    role text not null default 'client'
        check (role in ('client', 'manager', 'cleaner', 'system_admin')),
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Email is unique regardless of letter case.
create unique index if not exists users_email_unique_idx
    on public.users (lower(email));

create index if not exists users_role_idx
    on public.users (role);

-- Keep updated_at current on every UPDATE.
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists users_set_updated_at on public.users;

create trigger users_set_updated_at
    before update on public.users
    for each row
    execute function public.set_updated_at();

-- Row Level Security is on with no public policies: only the backend
-- (service role) can read or write users. Policies per role will be added
-- when authorization rules are defined.
alter table public.users enable row level security;
