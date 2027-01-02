-- Provider-neutral external identity binding; internal UUID remains stable.
-- Local-first schema artifact; no provider is selected or provisioned.
create table if not exists private.identity_bindings (
 id uuid primary key default gen_random_uuid(),
 issuer text not null check (length(issuer) between 1 and 2048),
 subject text not null check (length(subject) between 1 and 2048),
 user_id uuid not null references auth.users(id) on delete restrict,
 created_at timestamptz not null default now(),
 created_by uuid references auth.users(id) on delete restrict,
 revoked_at timestamptz, revoked_by uuid references auth.users(id) on delete restrict,
 revocation_reason text,
 unique (issuer,subject),
 check ((revoked_at is null and revoked_by is null and revocation_reason is null)
  or (revoked_at is not null and revoked_by is not null and length(coalesce(revocation_reason,'')) between 1 and 2000))
);
create index if not exists identity_bindings_user_idx on private.identity_bindings(user_id) where revoked_at is null;
alter table private.identity_bindings enable row level security;
revoke all on private.identity_bindings from public, anon, authenticated;
-- Server-only binding management. No client-controlled subject, email, role or player UUID.
