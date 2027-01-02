-- PO-IAM-0.1 local-first authorization schema foundation.
-- Proposal/testing artifact only. Does not implement production authentication.
create table if not exists private.role_grants (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete restrict,
  role_name text not null check (role_name in ('reviewer','adjudicator','administrator','support')),
  granted_by uuid references auth.users(id) on delete restrict,
  grant_reason text not null check (length(grant_reason) between 1 and 2000),
  valid_from timestamptz not null default now(),
  valid_until timestamptz,
  revoked_at timestamptz,
  revoked_by uuid references auth.users(id) on delete restrict,
  revocation_reason text,
  created_at timestamptz not null default now(),
  check (valid_until is null or valid_until > valid_from),
  check ((revoked_at is null and revoked_by is null and revocation_reason is null)
      or (revoked_at is not null and revoked_by is not null and length(coalesce(revocation_reason,'')) > 0))
);
create unique index if not exists role_grants_one_active_role
  on private.role_grants(user_id, role_name)
  where revoked_at is null;

create table if not exists private.case_assignments (
  id uuid primary key default gen_random_uuid(),
  case_type text not null check (case_type in ('submission_review','achievement_adjudication','appeal_review')),
  case_id uuid not null,
  assignee_user_id uuid not null references auth.users(id) on delete restrict,
  assigned_by uuid not null references auth.users(id) on delete restrict,
  assignment_reason text not null check (length(assignment_reason) between 1 and 2000),
  assigned_at timestamptz not null default now(),
  valid_until timestamptz,
  revoked_at timestamptz,
  revoked_by uuid references auth.users(id) on delete restrict,
  revocation_reason text,
  status text not null default 'active' check (status in ('active','completed','revoked','expired')),
  check (valid_until is null or valid_until > assigned_at),
  check ((status <> 'revoked') or (revoked_at is not null and revoked_by is not null and length(coalesce(revocation_reason,'')) > 0))
);
create index if not exists case_assignments_actor_idx
  on private.case_assignments(assignee_user_id, case_type, status, valid_until);
create unique index if not exists case_assignments_one_active_actor
  on private.case_assignments(case_type, case_id, assignee_user_id)
  where status = 'active' and revoked_at is null;

create table if not exists private.conflict_declarations (
  id uuid primary key default gen_random_uuid(),
  case_type text not null check (case_type in ('submission_review','achievement_adjudication','appeal_review')),
  case_id uuid not null,
  user_id uuid not null references auth.users(id) on delete restrict,
  conflict_status text not null check (conflict_status in ('none_declared','conflict_declared','review_required')),
  declaration text not null check (length(declaration) between 1 and 4000),
  declared_at timestamptz not null default now(),
  reviewed_by uuid references auth.users(id) on delete restrict,
  resolution text,
  resolved_at timestamptz,
  check ((resolved_at is null and reviewed_by is null and resolution is null)
      or (resolved_at is not null and reviewed_by is not null and length(coalesce(resolution,'')) > 0))
);
create index if not exists conflict_declarations_case_idx
  on private.conflict_declarations(case_type, case_id, user_id, declared_at desc);

create table if not exists private.authorization_events (
  id uuid primary key default gen_random_uuid(),
  event_type text not null check (event_type in (
    'role_granted','role_revoked','case_assigned','case_reassigned',
    'case_assignment_revoked','conflict_declared','conflict_resolved',
    'privileged_access_granted','privileged_access_revoked'
  )),
  actor_id uuid references auth.users(id) on delete restrict,
  subject_user_id uuid references auth.users(id) on delete restrict,
  case_type text,
  case_id uuid,
  role_name text,
  reason text not null check (length(reason) between 1 and 2000),
  occurred_at timestamptz not null default now(),
  details jsonb not null default '{}'::jsonb check (jsonb_typeof(details) = 'object')
);
create index if not exists authorization_events_timeline_idx
  on private.authorization_events(occurred_at, id);

alter table private.role_grants enable row level security;
alter table private.case_assignments enable row level security;
alter table private.conflict_declarations enable row level security;
alter table private.authorization_events enable row level security;

revoke all on all tables in schema private from public, anon, authenticated;
grant usage on schema private to authenticated;
-- No direct client writes. A future reviewed server-side workflow will be the only writer.
grant select on private.governance_roles, private.role_grants, private.case_assignments,
  private.conflict_declarations, private.authorization_events to authenticated;

drop policy if exists role_grants_select_self on private.role_grants;
create policy role_grants_select_self on private.role_grants for select to authenticated
  using (user_id = auth.uid());
drop policy if exists case_assignments_select_assignee on private.case_assignments;
create policy case_assignments_select_assignee on private.case_assignments for select to authenticated
  using (assignee_user_id = auth.uid());
drop policy if exists conflict_declarations_select_self on private.conflict_declarations;
create policy conflict_declarations_select_self on private.conflict_declarations for select to authenticated
  using (user_id = auth.uid());
-- Authorization events are intentionally not readable directly by clients.
revoke select on private.authorization_events from authenticated;

-- Privileged writes are intentionally not exposed until an authenticated,
-- server-controlled transaction workflow is implemented and reviewed.
