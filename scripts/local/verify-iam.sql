\set ON_ERROR_STOP on
begin;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
set local role authenticated;
do $$ begin
 if (select count(*) from private.role_grants) <> 0 then raise exception 'FAIL: player read role grants'; end if;
 if (select count(*) from private.case_assignments) <> 0 then raise exception 'FAIL: player read assignments'; end if;
 if (select count(*) from private.conflict_declarations) <> 0 then raise exception 'FAIL: player read conflicts'; end if;
 begin
  insert into private.role_grants(user_id,role_name,granted_by,grant_reason) values (auth.uid(),'adjudicator',auth.uid(),'self escalation');
  raise exception 'FAIL: player created role grant';
 exception when insufficient_privilege then null; end;
 begin
  insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason) values ('submission_review',gen_random_uuid(),auth.uid(),auth.uid(),'self assignment');
  raise exception 'FAIL: player created assignment';
 exception when insufficient_privilege then null; end;
 begin
  insert into private.conflict_declarations(case_type,case_id,user_id,conflict_status,declaration) values ('submission_review',gen_random_uuid(),auth.uid(),'none_declared','fake declaration');
  raise exception 'FAIL: player wrote conflict declaration';
 exception when insufficient_privilege then null; end;
 begin
  insert into private.authorization_events(event_type,actor_id,reason) values ('role_granted',auth.uid(),'forged event');
  raise exception 'FAIL: player wrote authorization event';
 exception when insufficient_privilege then null; end;
end $$;
reset role;
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason)
 values ('submission_review','10000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000005','local RLS assignment fixture');
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',true);
set local role authenticated;
do $$ begin
 if (select count(*) from private.role_grants where role_name='reviewer') <> 1 then raise exception 'FAIL: reviewer cannot read own role grant'; end if;
 if (select count(*) from private.case_assignments) <> 1 then raise exception 'FAIL: reviewer cannot read own assignment'; end if;
 begin
  perform count(*) from private.authorization_events;
  raise exception 'FAIL: reviewer read restricted authorization events';
 exception when insufficient_privilege then null; end;
end $$;
reset role;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',true);
set local role authenticated;
do $$ begin
 if (select count(*) from private.case_assignments) <> 0 then raise exception 'FAIL: cross-user assignment visibility'; end if;
end $$;
reset role;
rollback;
\echo LOCAL_IAM_RLS_SECURITY_TESTS_PASSED
