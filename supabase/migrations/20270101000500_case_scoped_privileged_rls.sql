-- Replace broad role-only access with active role + exact case assignment.
create or replace function private.po_has_active_role(p_role text)
returns boolean language sql stable security definer set search_path=pg_catalog,private
as $$ select exists(select 1 from private.role_grants g where g.user_id=auth.uid() and g.role_name=p_role and g.revoked_at is null and g.valid_from<=now() and (g.valid_until is null or g.valid_until>now())) $$;
create or replace function private.po_has_case_assignment(p_type text,p_case_id uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private
as $$ select exists(select 1 from private.case_assignments a where a.case_type=p_type and a.case_id=p_case_id and a.assignee_user_id=auth.uid() and a.status='active' and a.revoked_at is null and a.assigned_at<=now() and (a.valid_until is null or a.valid_until>now())) and not exists(select 1 from private.conflict_declarations c where c.case_type=p_type and c.case_id=p_case_id and c.user_id=auth.uid() and c.conflict_status in ('conflict_declared','review_required') and c.resolved_at is null) $$;

-- SECURITY DEFINER lookup avoids a cross-table RLS recursion/visibility
-- dependency when a submission is selected through its assigned assessment.
create or replace function private.po_has_adjudication_assignment_for_submission(p_submission_id uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private,public
as $$ select private.po_has_active_role('adjudicator') and exists (
  select 1 from public.review_assessments a
  where a.submission_id=p_submission_id
    and private.po_has_case_assignment('achievement_adjudication',a.id)
) $$;

-- Resolve appeal-review ownership under definer privileges.
create or replace function private.po_has_appeal_assignment_for_decision(p_decision_id uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private,public
as $$
 select private.po_has_active_role('adjudicator') and exists (
  select 1 from public.achievement_appeals a
  where a.decision_id=p_decision_id
    and private.po_has_case_assignment('appeal_review',a.id)
 )
$$;

-- Resolve the newly-created review row to its exact appeal assignment.
create or replace function private.po_has_appeal_review_assignment(p_review_id uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private,public
as $$
 select private.po_has_active_role('adjudicator') and exists (
  select 1 from public.appeal_reviews r
  where r.id=p_review_id and private.po_has_case_assignment('appeal_review',r.appeal_id)
 )
$$;

-- Audit events are visible only through a concrete assigned case. Unknown
-- entity types intentionally fail closed.
create or replace function private.po_audit_event_in_assigned_case(p_entity_type text,p_entity_id uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private,public
as $$
 select case p_entity_type
  when 'mission_submissions' then private.po_has_active_role('adjudicator') and private.po_has_case_assignment('submission_review',p_entity_id)
  when 'review_assessments' then private.po_has_active_role('adjudicator') and private.po_has_case_assignment('achievement_adjudication',p_entity_id)
  when 'achievement_decisions' then private.po_has_active_role('adjudicator') and exists(select 1 from public.achievement_decisions d where d.id=p_entity_id and private.po_has_case_assignment('achievement_adjudication',d.assessment_id))
  when 'achievement_appeals' then private.po_has_active_role('adjudicator') and private.po_has_case_assignment('appeal_review',p_entity_id)
  when 'appeal_reviews' then private.po_has_active_role('adjudicator') and exists(select 1 from public.appeal_reviews r where r.id=p_entity_id and private.po_has_case_assignment('appeal_review',r.appeal_id))
  when 'decision_corrections' then private.po_has_active_role('adjudicator') and exists(select 1 from public.decision_corrections c join public.appeal_reviews r on r.id=c.appeal_review_id where c.id=p_entity_id and private.po_has_case_assignment('appeal_review',r.appeal_id))
  else false
 end
$$;

revoke all on function private.po_has_active_role(text) from public,anon;
revoke all on function private.po_has_case_assignment(text,uuid) from public,anon;
revoke all on function private.po_has_adjudication_assignment_for_submission(uuid) from public,anon;
revoke all on function private.po_audit_event_in_assigned_case(text,uuid) from public,anon;
revoke all on function private.po_has_appeal_assignment_for_decision(uuid) from public,anon;
revoke all on function private.po_has_appeal_review_assignment(uuid) from public,anon;
grant execute on function private.po_has_active_role(text),private.po_has_case_assignment(text,uuid),
 private.po_has_adjudication_assignment_for_submission(uuid),private.po_audit_event_in_assigned_case(text,uuid), private.po_has_appeal_assignment_for_decision(uuid),private.po_has_appeal_review_assignment(uuid) to authenticated;

drop policy if exists submissions_reviewer_select_m002 on public.mission_submissions;
create policy submissions_reviewer_select_m002 on public.mission_submissions for select to authenticated
 using(mission_id='002' and private.po_has_active_role('reviewer') and private.po_has_case_assignment('submission_review',id));
drop policy if exists submissions_adjudicator_select_m002 on public.mission_submissions;
create policy submissions_adjudicator_select_m002 on public.mission_submissions for select to authenticated
 using(mission_id='002' and private.po_has_adjudication_assignment_for_submission(id));

drop policy if exists assessments_reviewer_select on public.review_assessments;
create policy assessments_reviewer_select on public.review_assessments for select to authenticated
 using(private.po_has_active_role('reviewer') and private.po_has_case_assignment('submission_review',submission_id));
drop policy if exists assessments_reviewer_insert on public.review_assessments;
create policy assessments_reviewer_insert on public.review_assessments for insert to authenticated
 with check(reviewer_id=auth.uid() and private.po_has_active_role('reviewer') and private.po_has_case_assignment('submission_review',submission_id)
 and exists(select 1 from public.mission_submissions s where s.id=submission_id and s.mission_id='002'));
drop policy if exists assessments_adjudicator_select on public.review_assessments;
create policy assessments_adjudicator_select on public.review_assessments for select to authenticated
 using(private.po_has_active_role('adjudicator') and private.po_has_case_assignment('achievement_adjudication',id));

drop policy if exists decisions_adjudicator_select on public.achievement_decisions;
create policy decisions_adjudicator_select on public.achievement_decisions for select to authenticated
 using(private.po_has_active_role('adjudicator') and private.po_has_case_assignment('achievement_adjudication',assessment_id));
drop policy if exists decisions_adjudicator_insert on public.achievement_decisions;
create policy decisions_adjudicator_insert on public.achievement_decisions for insert to authenticated
 with check(decided_by=auth.uid() and private.po_has_active_role('adjudicator') and private.po_has_case_assignment('achievement_adjudication',assessment_id)
 and exists(select 1 from public.review_assessments a where a.id=achievement_decisions.assessment_id and a.submission_id=achievement_decisions.submission_id
 and (achievement_decisions.decision_status<>'awarded' or a.finding='sufficient')));

drop policy if exists appeals_adjudicator_select on public.achievement_appeals;
create policy appeals_adjudicator_select on public.achievement_appeals for select to authenticated
 using(private.po_has_active_role('adjudicator') and private.po_has_case_assignment('appeal_review',id));
drop policy if exists appeal_reviews_adjudicator_select on public.appeal_reviews;
create policy appeal_reviews_adjudicator_select on public.appeal_reviews for select to authenticated
 using(private.po_has_active_role('adjudicator') and exists(select 1 from public.achievement_appeals a where a.id=appeal_id and private.po_has_case_assignment('appeal_review',a.id)));
drop policy if exists appeal_reviews_adjudicator_insert on public.appeal_reviews;
create policy appeal_reviews_adjudicator_insert on public.appeal_reviews for insert to authenticated
 with check(adjudicator_id=auth.uid() and private.po_has_active_role('adjudicator') and exists(select 1 from public.achievement_appeals a where a.id=appeal_id and private.po_has_case_assignment('appeal_review',a.id)));
drop policy if exists corrections_adjudicator_select on public.decision_corrections;
create policy corrections_adjudicator_select on public.decision_corrections for select to authenticated
 using(private.po_has_active_role('adjudicator') and exists(select 1 from public.appeal_reviews r join public.achievement_appeals a on a.id=r.appeal_id where r.id=appeal_review_id and private.po_has_case_assignment('appeal_review',a.id)));
drop policy if exists corrections_adjudicator_insert on public.decision_corrections;
create policy corrections_adjudicator_insert on public.decision_corrections for insert to authenticated
 with check(private.po_has_appeal_review_assignment(appeal_review_id));

drop policy if exists audit_adjudicator_select on public.governance_audit_events;
create policy audit_adjudicator_select on public.governance_audit_events for select to authenticated
 using(private.po_audit_event_in_assigned_case(entity_type,entity_id));
