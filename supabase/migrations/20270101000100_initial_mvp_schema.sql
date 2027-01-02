-- Professional Odyssey MVP 0.2 — local-first schema foundation.
-- Supabase-compatible intent; validate against real Supabase before deployment.
create extension if not exists pgcrypto;
create schema if not exists private;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text check (display_name is null or length(display_name) <= 80),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.mission_submissions (
  id uuid primary key default gen_random_uuid(),
  player_id uuid not null references auth.users(id) on delete restrict,
  mission_id text not null check (mission_id in ('001','002')),
  mission_version text not null check (length(mission_version) between 1 and 40),
  rubric_version text not null check (length(rubric_version) between 1 and 40),
  content_snapshot jsonb not null check (jsonb_typeof(content_snapshot) = 'object'),
  status text not null default 'submitted' check (status in ('submitted','withdrawn')),
  supersedes_submission_id uuid references public.mission_submissions(id) on delete restrict,
  submitted_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  unique (id, player_id)
);

create table if not exists private.governance_roles (
  user_id uuid not null references auth.users(id) on delete cascade,
  role_name text not null check (role_name in ('reviewer','adjudicator')),
  granted_at timestamptz not null default now(),
  granted_by uuid references auth.users(id) on delete set null,
  primary key (user_id, role_name)
);

create table if not exists public.review_assessments (
  id uuid primary key default gen_random_uuid(),
  submission_id uuid not null references public.mission_submissions(id) on delete restrict,
  reviewer_id uuid not null references auth.users(id) on delete restrict,
  rubric_version text not null,
  finding text not null check (finding in ('sufficient','insufficient','inconclusive')),
  rationale text not null check (length(rationale) > 0),
  limitations text not null default '',
  reviewed_at timestamptz not null default now()
);

create table if not exists public.achievement_decisions (
  id uuid primary key default gen_random_uuid(),
  submission_id uuid not null references public.mission_submissions(id) on delete restrict,
  assessment_id uuid not null references public.review_assessments(id) on delete restrict,
  player_id uuid not null references auth.users(id) on delete restrict,
  achievement_code text not null,
  receipt_version text not null,
  scope text not null,
  exclusions text not null,
  decision_status text not null check (decision_status in ('awarded','not_awarded')),
  workflow_status text not null default 'issued' check (workflow_status in ('issued','under_appeal','superseded','revoked')),
  decided_by uuid not null references auth.users(id) on delete restrict,
  reason text not null,
  decided_at timestamptz not null default now()
);

create table if not exists public.achievement_appeals (
  id uuid primary key default gen_random_uuid(),
  decision_id uuid not null references public.achievement_decisions(id) on delete restrict,
  player_id uuid not null references auth.users(id) on delete restrict,
  grounds text not null check (length(grounds) between 1 and 8000),
  requested_outcome text not null check (length(requested_outcome) between 1 and 2000),
  submitted_at timestamptz not null default now()
);

create table if not exists public.appeal_reviews (
  id uuid primary key default gen_random_uuid(),
  appeal_id uuid not null unique references public.achievement_appeals(id) on delete restrict,
  adjudicator_id uuid not null references auth.users(id) on delete restrict,
  outcome text not null check (outcome in ('upheld','reopened','corrected')),
  rationale text not null check (length(rationale) between 1 and 8000),
  reviewed_at timestamptz not null default now()
);

create table if not exists public.decision_corrections (
  id uuid primary key default gen_random_uuid(),
  appeal_review_id uuid not null unique references public.appeal_reviews(id) on delete restrict,
  original_decision_id uuid not null references public.achievement_decisions(id) on delete restrict,
  corrected_decision_status text not null check (corrected_decision_status in ('awarded','not_awarded')),
  corrected_scope text not null,
  corrected_exclusions text not null,
  reason text not null check (length(reason) between 1 and 8000),
  corrected_at timestamptz not null default now()
);

create index if not exists mission_submissions_player_idx on public.mission_submissions(player_id, submitted_at desc);
create index if not exists review_assessments_submission_idx on public.review_assessments(submission_id, reviewed_at desc);
create index if not exists achievement_decisions_player_idx on public.achievement_decisions(player_id, decided_at desc);
create unique index if not exists achievement_decisions_assessment_unique on public.achievement_decisions(assessment_id);

alter table public.profiles enable row level security;
alter table public.mission_submissions enable row level security;
alter table public.review_assessments enable row level security;
alter table public.achievement_decisions enable row level security;
alter table private.governance_roles enable row level security;

-- Private role table is not exposed through the API. Policies on public records
-- consult this trusted table; user-editable JWT metadata is never authoritative.
revoke all on schema private from public, anon, authenticated;
revoke all on all tables in schema private from public, anon, authenticated;
grant usage on schema private to authenticated;
grant select on private.governance_roles to authenticated;
create policy governance_roles_select_self on private.governance_roles for select to authenticated
  using (user_id = auth.uid());

create policy profiles_select_own on public.profiles for select to authenticated
  using (id = auth.uid());
create policy profiles_insert_own on public.profiles for insert to authenticated
  with check (id = auth.uid());
create policy profiles_update_own on public.profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid());

create policy submissions_select_own on public.mission_submissions for select to authenticated
  using (player_id = auth.uid());
create policy submissions_insert_own on public.mission_submissions for insert to authenticated
  with check (player_id = auth.uid());
create policy submissions_reviewer_select_m002 on public.mission_submissions for select to authenticated
  using (mission_id = '002' and exists (
    select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'reviewer'
  ));
create policy submissions_adjudicator_select_m002 on public.mission_submissions for select to authenticated
  using (mission_id = '002' and exists (
    select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'adjudicator'
  ));
-- Submitted snapshots are immutable; withdrawal/revision requires a future
-- controlled event path, not direct client mutation.

create policy assessments_reviewer_select on public.review_assessments for select to authenticated
  using (exists (select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'reviewer'));
create policy assessments_reviewer_insert on public.review_assessments for insert to authenticated
  with check (reviewer_id = auth.uid()
    and exists (select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'reviewer')
    and exists (select 1 from public.mission_submissions s where s.id = submission_id and s.mission_id = '002'));
create policy decisions_player_select on public.achievement_decisions for select to authenticated
  using (player_id = auth.uid());
create policy assessments_adjudicator_select on public.review_assessments for select to authenticated
  using (exists (select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'adjudicator'));
create policy decisions_adjudicator_select on public.achievement_decisions for select to authenticated
  using (exists (select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'adjudicator'));
create policy decisions_adjudicator_insert on public.achievement_decisions for insert to authenticated
  with check (decided_by = auth.uid()
    and exists (select 1 from private.governance_roles r where r.user_id = auth.uid() and r.role_name = 'adjudicator')
    and exists (select 1 from public.review_assessments a
      where a.id = achievement_decisions.assessment_id
        and a.submission_id = achievement_decisions.submission_id
        and (achievement_decisions.decision_status <> 'awarded' or a.finding = 'sufficient')));

create policy appeals_player_select on public.achievement_appeals for select to authenticated
  using (player_id = auth.uid());
create policy appeals_player_insert on public.achievement_appeals for insert to authenticated
  with check (player_id = auth.uid() and exists (
    select 1 from public.achievement_decisions d
    where d.id = decision_id and d.player_id = auth.uid()
  ));
create policy appeals_adjudicator_select on public.achievement_appeals for select to authenticated
  using (exists (select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
create policy appeal_reviews_player_select on public.appeal_reviews for select to authenticated
  using (exists (select 1 from public.achievement_appeals a where a.id=appeal_id and a.player_id=auth.uid()));
create policy appeal_reviews_adjudicator_select on public.appeal_reviews for select to authenticated
  using (exists (select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
create policy appeal_reviews_adjudicator_insert on public.appeal_reviews for insert to authenticated
  with check (adjudicator_id=auth.uid() and exists (
    select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'
  ));
create policy corrections_player_select on public.decision_corrections for select to authenticated
  using (exists (select 1 from public.achievement_decisions d where d.id=original_decision_id and d.player_id=auth.uid()));
create policy corrections_adjudicator_select on public.decision_corrections for select to authenticated
  using (exists (select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
create policy corrections_adjudicator_insert on public.decision_corrections for insert to authenticated
  with check (exists (select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));

-- Reviewer/adjudicator writes are limited to their own role and scoped records.
-- Appeals and receipt supersession remain future controlled workflows.

-- Explicit least-privilege grants. Do not rely on project default privileges.
revoke all on public.profiles, public.mission_submissions,
  public.review_assessments, public.achievement_decisions,
  public.achievement_appeals, public.appeal_reviews, public.decision_corrections
  from anon, authenticated;
grant select, insert, update on public.profiles to authenticated;
grant select, insert on public.mission_submissions to authenticated;
grant select, insert on public.review_assessments to authenticated;
grant select, insert on public.achievement_decisions to authenticated;
grant select, insert on public.achievement_appeals to authenticated;
grant select, insert on public.appeal_reviews to authenticated;
grant select, insert on public.decision_corrections to authenticated;
