-- Append-only appeal and correction lifecycle. Local/Supabase-compatible draft.
create table if not exists public.achievement_appeals (
 id uuid primary key default gen_random_uuid(),
 decision_id uuid not null references public.achievement_decisions(id) on delete restrict,
 player_id uuid not null references auth.users(id) on delete restrict,
 grounds text not null check(length(grounds) between 1 and 8000),
 requested_outcome text not null check(length(requested_outcome) between 1 and 2000),
 submitted_at timestamptz not null default now()
);
create table if not exists public.appeal_reviews (
 id uuid primary key default gen_random_uuid(),
 appeal_id uuid not null unique references public.achievement_appeals(id) on delete restrict,
 adjudicator_id uuid not null references auth.users(id) on delete restrict,
 outcome text not null check(outcome in ('upheld','reopened','corrected')),
 rationale text not null check(length(rationale) between 1 and 8000),
 reviewed_at timestamptz not null default now()
);
create table if not exists public.decision_corrections (
 id uuid primary key default gen_random_uuid(),
 appeal_review_id uuid not null unique references public.appeal_reviews(id) on delete restrict,
 original_decision_id uuid not null references public.achievement_decisions(id) on delete restrict,
 corrected_decision_status text not null check(corrected_decision_status in ('awarded','not_awarded')),
 corrected_scope text not null,
 corrected_exclusions text not null,
 reason text not null check(length(reason) between 1 and 8000),
 corrected_at timestamptz not null default now()
);
alter table public.achievement_appeals enable row level security;
alter table public.appeal_reviews enable row level security;
alter table public.decision_corrections enable row level security;
revoke all on public.achievement_appeals,public.appeal_reviews,public.decision_corrections from anon,authenticated;
grant select,insert on public.achievement_appeals,public.appeal_reviews,public.decision_corrections to authenticated;
drop policy if exists appeals_player_select on public.achievement_appeals;
create policy appeals_player_select on public.achievement_appeals for select to authenticated using(player_id=auth.uid());
drop policy if exists appeals_player_insert on public.achievement_appeals;
create policy appeals_player_insert on public.achievement_appeals for insert to authenticated with check(player_id=auth.uid() and exists(select 1 from public.achievement_decisions d where d.id=decision_id and d.player_id=auth.uid()));
drop policy if exists appeals_adjudicator_select on public.achievement_appeals;
create policy appeals_adjudicator_select on public.achievement_appeals for select to authenticated using(exists(select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
drop policy if exists appeal_reviews_player_select on public.appeal_reviews;
create policy appeal_reviews_player_select on public.appeal_reviews for select to authenticated using(exists(select 1 from public.achievement_appeals a where a.id=appeal_id and a.player_id=auth.uid()));
drop policy if exists appeal_reviews_adjudicator_select on public.appeal_reviews;
create policy appeal_reviews_adjudicator_select on public.appeal_reviews for select to authenticated using(exists(select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
drop policy if exists appeal_reviews_adjudicator_insert on public.appeal_reviews;
create policy appeal_reviews_adjudicator_insert on public.appeal_reviews for insert to authenticated with check(adjudicator_id=auth.uid() and exists(select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
drop policy if exists corrections_player_select on public.decision_corrections;
create policy corrections_player_select on public.decision_corrections for select to authenticated using(exists(select 1 from public.achievement_decisions d where d.id=original_decision_id and d.player_id=auth.uid()));
drop policy if exists corrections_adjudicator_select on public.decision_corrections;
create policy corrections_adjudicator_select on public.decision_corrections for select to authenticated using(exists(select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
drop policy if exists corrections_adjudicator_insert on public.decision_corrections;
create policy corrections_adjudicator_insert on public.decision_corrections for insert to authenticated with check(exists(select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));
