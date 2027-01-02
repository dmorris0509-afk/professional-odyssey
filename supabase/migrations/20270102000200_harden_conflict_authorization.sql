-- Defense-in-depth conflict and reassignment authorization.
create unique index if not exists conflict_declarations_one_unresolved_per_actor_case
on private.conflict_declarations(case_type,case_id,user_id) where resolved_at is null;

create or replace function private.po_declare_conflict(p_case_type text,p_case_id uuid,p_status text,p_declaration text)
returns jsonb language plpgsql security definer set search_path=pg_catalog,private,public
as $$
declare v_id uuid; v_role text;
begin
 if auth.uid() is null then raise exception 'authenticated actor required'; end if;
 if p_case_type is null or p_case_id is null or p_status is null or p_declaration is null
 or p_case_type not in ('submission_review','achievement_adjudication','appeal_review')
 or p_status not in ('conflict_declared','review_required')
 or length(trim(p_declaration)) not between 1 and 4000 then raise exception 'invalid declaration'; end if;
 v_role := case when p_case_type='submission_review' then 'reviewer' else 'adjudicator' end;
 if not private.po_has_active_role(v_role) then raise exception 'case-specific role required'; end if;
 perform pg_advisory_xact_lock(hashtextextended(p_case_type||':'||p_case_id::text,0));
 if not exists(select 1 from private.case_assignments a where a.case_type=p_case_type and a.case_id=p_case_id and a.assignee_user_id=auth.uid() and a.status='active' and a.revoked_at is null and a.assigned_at<=now() and (a.valid_until is null or a.valid_until>now())) then raise exception 'active assignment required'; end if;
 insert into private.conflict_declarations(case_type,case_id,user_id,conflict_status,declaration)
 values(p_case_type,p_case_id,auth.uid(),p_status,p_declaration) returning id into v_id;
 insert into private.authorization_events(event_type,actor_id,subject_user_id,case_type,case_id,reason,details)
 values('conflict_declared',auth.uid(),auth.uid(),p_case_type,p_case_id,p_declaration,jsonb_build_object('declaration_id',v_id,'conflict_status',p_status));
 return (select jsonb_build_object('id',id,'case_type',case_type,'case_id',case_id,'conflict_status',conflict_status,'declared_at',declared_at) from private.conflict_declarations where id=v_id);
end $$;

create or replace function private.po_resolve_conflict(p_declaration_id uuid,p_resolution text)
returns jsonb language plpgsql security definer set search_path=pg_catalog,private,public
as $$
declare r private.conflict_declarations%rowtype;
begin
 if auth.uid() is null or not private.po_has_active_role('administrator') then raise exception 'administrator role required'; end if;
 if p_declaration_id is null or p_resolution is null or length(trim(p_resolution)) not between 1 and 2000 then raise exception 'resolution required'; end if;
 select * into r from private.conflict_declarations where id=p_declaration_id for update;
 if not found or r.resolved_at is not null then return null; end if;
 if r.user_id=auth.uid() then raise exception 'declarant cannot resolve own conflict'; end if;
 update private.conflict_declarations set reviewed_by=auth.uid(),resolution=p_resolution,resolved_at=now() where id=p_declaration_id;
 insert into private.authorization_events(event_type,actor_id,subject_user_id,case_type,case_id,reason,details)
 values('conflict_resolved',auth.uid(),r.user_id,r.case_type,r.case_id,p_resolution,jsonb_build_object('declaration_id',r.id));
 return jsonb_build_object('declaration_id',r.id,'case_type',r.case_type,'case_id',r.case_id,'subject_user_id',r.user_id,'resolved_by',auth.uid(),'resolution',p_resolution);
end $$;

create or replace function private.po_reassign_case(p_case_type text,p_case_id uuid,p_new_assignee uuid,p_reason text)
returns jsonb language plpgsql security definer set search_path=pg_catalog,private,public
as $$
declare v_role text; v_count integer; v_new_id uuid;
begin
 if auth.uid() is null or not private.po_has_active_role('administrator') then raise exception 'administrator role required'; end if;
 if p_case_type is null or p_case_id is null or p_new_assignee is null or p_reason is null
 or p_case_type not in ('submission_review','achievement_adjudication','appeal_review')
 or length(trim(p_reason)) not between 1 and 2000 then raise exception 'invalid reassignment'; end if;
 v_role := case when p_case_type='submission_review' then 'reviewer' else 'adjudicator' end;
 perform pg_advisory_xact_lock(hashtextextended(p_case_type||':'||p_case_id::text,0));
 if p_new_assignee=auth.uid() then raise exception 'administrator cannot self-assign case'; end if;
 if not exists(select 1 from private.role_grants g where g.user_id=p_new_assignee and g.role_name=v_role and g.revoked_at is null and g.valid_from<=now() and (g.valid_until is null or g.valid_until>now())) then raise exception 'new assignee lacks active role'; end if;
 if exists(select 1 from private.conflict_declarations c where c.case_type=p_case_type and c.case_id=p_case_id and c.user_id=p_new_assignee and c.resolved_at is null) then raise exception 'new assignee has unresolved conflict'; end if;
 if p_case_type='submission_review' and not exists(select 1 from public.mission_submissions s where s.id=p_case_id and s.mission_id='002') then raise exception 'submission case not found'; end if;
 if p_case_type='achievement_adjudication' and not exists(select 1 from public.review_assessments a where a.id=p_case_id) then raise exception 'assessment case not found'; end if;
 if p_case_type='appeal_review' and not exists(select 1 from public.achievement_appeals a where a.id=p_case_id) then raise exception 'appeal case not found'; end if;
 update private.case_assignments set status='revoked',revoked_at=now(),revoked_by=auth.uid(),revocation_reason=p_reason
 where case_type=p_case_type and case_id=p_case_id and status='active' and revoked_at is null;
 get diagnostics v_count = row_count;
 insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason)
 values(p_case_type,p_case_id,p_new_assignee,auth.uid(),p_reason) returning id into v_new_id;
 insert into private.authorization_events(event_type,actor_id,subject_user_id,case_type,case_id,reason,details)
 values('case_reassigned',auth.uid(),p_new_assignee,p_case_type,p_case_id,p_reason,jsonb_build_object('new_assignment_id',v_new_id,'revoked_assignment_count',v_count));
 return jsonb_build_object('revoked_count',v_count,'new_assignment_id',v_new_id,'new_assignee_user_id',p_new_assignee);
end $$;

revoke all on function private.po_declare_conflict(text,uuid,text,text) from public,anon;
revoke all on function private.po_resolve_conflict(uuid,text) from public,anon;
revoke all on function private.po_reassign_case(text,uuid,uuid,text) from public,anon;
grant execute on function private.po_declare_conflict(text,uuid,text,text),private.po_resolve_conflict(uuid,text),private.po_reassign_case(text,uuid,uuid,text) to authenticated;
