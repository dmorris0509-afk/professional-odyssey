\set ON_ERROR_STOP on
begin;
-- Case-type role mismatch: reviewer must not declare an adjudication conflict.
insert into private.role_grants(user_id,role_name,granted_by,grant_reason)
values ('00000000-0000-0000-0000-000000000002','reviewer','00000000-0000-0000-0000-000000000005','adversarial test')
on conflict do nothing;
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason)
values ('submission_review','20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000005','adversarial test');
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',true);
set local role authenticated;
do $$ begin
 begin
  perform private.po_declare_conflict('achievement_adjudication','20000000-0000-0000-0000-000000000001','conflict_declared','wrong role test');
  raise exception 'FAIL reviewer declared adjudication conflict';
 exception when others then
  if sqlerrm='FAIL reviewer declared adjudication conflict' then raise; end if;
 end;
end $$;
reset role;
-- An administrator who is the declarant cannot resolve their own declaration.
insert into private.conflict_declarations(case_type,case_id,user_id,conflict_status,declaration)
values ('submission_review','20000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000005','conflict_declared','self-resolution adversarial test');
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000005',true);
set local role authenticated;
do $$ declare v_id uuid; begin
 select id into v_id from private.conflict_declarations where case_id='20000000-0000-0000-0000-000000000002';
 begin
  perform private.po_resolve_conflict(v_id,'self resolve attempt');
  raise exception 'FAIL administrator resolved own declaration';
 exception when others then
  if sqlerrm='FAIL administrator resolved own declaration' then raise; end if;
 end;
end $$;
reset role;
-- A reassignment to a nonexistent case must fail closed.
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000005',true);
set local role authenticated;
do $$ begin
 begin
  perform private.po_reassign_case('submission_review','20000000-0000-0000-0000-000000000099','00000000-0000-0000-0000-000000000002','nonexistent case test');
  raise exception 'FAIL reassigned nonexistent case';
 exception when others then
  if sqlerrm='FAIL reassigned nonexistent case' then raise; end if;
 end;
end $$;
reset role;
rollback;
\echo LOCAL_CONFLICT_FUNCTION_ADVERSARIAL_TESTS_PASSED
