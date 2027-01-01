create table if not exists public.governance_audit_events (
 event_id uuid primary key default gen_random_uuid(),
 entity_type text not null,
 entity_id uuid not null,
 event_type text not null,
 actor_id uuid,
 occurred_at timestamptz not null default clock_timestamp(),
 details jsonb not null default '{}'::jsonb,
 previous_event_hash text,
 event_hash text not null
);
create index if not exists governance_audit_timeline_idx on public.governance_audit_events(occurred_at,event_id);
alter table public.governance_audit_events enable row level security;
revoke all on public.governance_audit_events from anon,authenticated;
grant select on public.governance_audit_events to authenticated;
drop policy if exists audit_adjudicator_select on public.governance_audit_events;
create policy audit_adjudicator_select on public.governance_audit_events for select to authenticated
 using(exists(select 1 from private.governance_roles r where r.user_id=auth.uid() and r.role_name='adjudicator'));

create or replace function public.po_write_audit_event()
returns trigger language plpgsql security definer
set search_path=pg_catalog,public
as $$
declare
 v_entity_type text := TG_TABLE_NAME;
 v_entity_id uuid;
 v_event_type text := lower(TG_OP);
 v_actor uuid;
 v_details jsonb;
 v_previous text;
 v_hash text;
begin
 if TG_OP='DELETE' then
   v_entity_id := (to_jsonb(OLD)->>'id')::uuid;
   v_details := jsonb_build_object('before',to_jsonb(OLD));
 else
   v_entity_id := (to_jsonb(NEW)->>'id')::uuid;
   v_details := jsonb_build_object('after',to_jsonb(NEW));
 end if;
 begin v_actor := auth.uid(); exception when others then v_actor := null; end;
 select event_hash into v_previous from public.governance_audit_events order by occurred_at desc,event_id desc limit 1;
 v_hash := encode(digest(coalesce(v_previous,'') || v_entity_type || v_entity_id::text || v_event_type || coalesce(v_actor::text,'') || v_details::text,'sha256'),'hex');
 insert into public.governance_audit_events(entity_type,entity_id,event_type,actor_id,details,previous_event_hash,event_hash)
 values(v_entity_type,v_entity_id,v_event_type,v_actor,v_details,v_previous,v_hash);
 if TG_OP='DELETE' then return OLD; else return NEW; end if;
end $$;
revoke all on function public.po_write_audit_event() from public,anon,authenticated;

create or replace function public.po_reject_audit_mutation()
returns trigger language plpgsql
as $$ begin raise exception 'governance audit events are append-only'; end $$;
drop trigger if exists governance_audit_no_mutation on public.governance_audit_events;
create trigger governance_audit_no_mutation before update or delete on public.governance_audit_events
for each row execute function public.po_reject_audit_mutation();

drop trigger if exists audit_mission_submission on public.mission_submissions;
create trigger audit_mission_submission after insert or update or delete on public.mission_submissions for each row execute function public.po_write_audit_event();
drop trigger if exists audit_review_assessment on public.review_assessments;
create trigger audit_review_assessment after insert or update or delete on public.review_assessments for each row execute function public.po_write_audit_event();
drop trigger if exists audit_achievement_decision on public.achievement_decisions;
create trigger audit_achievement_decision after insert or update or delete on public.achievement_decisions for each row execute function public.po_write_audit_event();
drop trigger if exists audit_achievement_appeal on public.achievement_appeals;
create trigger audit_achievement_appeal after insert or update or delete on public.achievement_appeals for each row execute function public.po_write_audit_event();
drop trigger if exists audit_appeal_review on public.appeal_reviews;
create trigger audit_appeal_review after insert or update or delete on public.appeal_reviews for each row execute function public.po_write_audit_event();
drop trigger if exists audit_decision_correction on public.decision_corrections;
create trigger audit_decision_correction after insert or update or delete on public.decision_corrections for each row execute function public.po_write_audit_event();
