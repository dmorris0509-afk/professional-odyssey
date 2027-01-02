-- Separation of duties and duplicate assessment controls.
create unique index if not exists review_assessments_one_per_submission on public.review_assessments(submission_id);
create or replace function private.po_reviewer_is_distinct_from_adjudicator(p_assessment_id uuid,p_actor uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private,public
as $$ select exists(select 1 from public.review_assessments a where a.id=p_assessment_id and a.reviewer_id<>p_actor) $$;
create or replace function private.po_appeal_adjudicator_is_independent(p_appeal_id uuid,p_actor uuid)
returns boolean language sql stable security definer set search_path=pg_catalog,private,public
as $$ select exists(select 1 from public.achievement_appeals ap join public.achievement_decisions d on d.id=ap.decision_id where ap.id=p_appeal_id and d.decided_by<>p_actor) $$;
revoke all on function private.po_reviewer_is_distinct_from_adjudicator(uuid,uuid) from public,anon;
revoke all on function private.po_appeal_adjudicator_is_independent(uuid,uuid) from public,anon;
grant execute on function private.po_reviewer_is_distinct_from_adjudicator(uuid,uuid),private.po_appeal_adjudicator_is_independent(uuid,uuid) to authenticated;
drop policy if exists decisions_adjudicator_insert on public.achievement_decisions;
create policy decisions_adjudicator_insert on public.achievement_decisions for insert to authenticated
with check(decided_by=auth.uid() and private.po_has_active_role('adjudicator')
 and private.po_has_case_assignment('achievement_adjudication',assessment_id)
 and private.po_reviewer_is_distinct_from_adjudicator(assessment_id,auth.uid())
 and exists(select 1 from public.review_assessments a where a.id=achievement_decisions.assessment_id
 and a.submission_id=achievement_decisions.submission_id
 and (achievement_decisions.decision_status<>'awarded' or a.finding='sufficient')));
drop policy if exists appeal_reviews_adjudicator_insert on public.appeal_reviews;
create policy appeal_reviews_adjudicator_insert on public.appeal_reviews for insert to authenticated
with check(adjudicator_id=auth.uid() and private.po_has_active_role('adjudicator')
 and private.po_has_appeal_assignment_for_decision((select a.decision_id from public.achievement_appeals a where a.id=appeal_id))
 and private.po_appeal_adjudicator_is_independent(appeal_id,auth.uid()));
create or replace function private.po_enforce_assignment_independence()
returns trigger language plpgsql security definer set search_path=pg_catalog,private,public
as $$
begin
 if new.case_type='achievement_adjudication' and not private.po_reviewer_is_distinct_from_adjudicator(new.case_id,new.assignee_user_id) then
  raise exception 'reviewer cannot adjudicate same assessment';
 end if;
 if new.case_type='appeal_review' and not private.po_appeal_adjudicator_is_independent(new.case_id,new.assignee_user_id) then
  raise exception 'original adjudicator cannot review appeal';
 end if;
 return new;
end $$;
revoke all on function private.po_enforce_assignment_independence() from public,anon,authenticated;
drop trigger if exists case_assignment_independence on private.case_assignments;
create trigger case_assignment_independence before insert on private.case_assignments
for each row execute function private.po_enforce_assignment_independence();
