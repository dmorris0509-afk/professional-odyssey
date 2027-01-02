\set ON_ERROR_STOP on
begin;
insert into private.role_grants(user_id,role_name,granted_by,grant_reason)
values ('00000000-0000-0000-0000-000000000002','reviewer','00000000-0000-0000-0000-000000000005','temporary reassignment test role') on conflict do nothing;
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason,valid_until)
values ('submission_review','20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000005','active control',now()+interval '1 hour');
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason,assigned_at,valid_until)
values ('submission_review','20000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000005','expired assignment',now()-interval '2 hours',now()-interval '1 hour');
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason,status,revoked_at,revoked_by,revocation_reason)
values ('submission_review','20000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000005','revoked assignment','revoked',now(),'00000000-0000-0000-0000-000000000005','test revocation');
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason,status,revoked_at,revoked_by,revocation_reason)
values ('submission_review','20000000-0000-0000-0000-000000000004','00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000005','old assignment','revoked',now(),'00000000-0000-0000-0000-000000000005','reassigned');
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason)
values ('submission_review','20000000-0000-0000-0000-000000000004','00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000005','replacement reviewer');
insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason)
values ('submission_review','20000000-0000-0000-0000-000000000005','00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000005','conflicted assignment');
insert into private.conflict_declarations(case_type,case_id,user_id,conflict_status,declaration)
values ('submission_review','20000000-0000-0000-0000-000000000005','00000000-0000-0000-0000-000000000003','conflict_declared','synthetic conflict fixture');
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',true);
set local role authenticated;
do $$ begin
 if not private.po_has_case_assignment('submission_review','20000000-0000-0000-0000-000000000001') then raise exception 'FAIL: active assignment denied'; end if;
 if private.po_has_case_assignment('submission_review','20000000-0000-0000-0000-000000000002') then raise exception 'FAIL: expired assignment remained authorized'; end if;
 if private.po_has_case_assignment('submission_review','20000000-0000-0000-0000-000000000003') then raise exception 'FAIL: revoked assignment remained authorized'; end if;
 if private.po_has_case_assignment('submission_review','20000000-0000-0000-0000-000000000004') then raise exception 'FAIL: reassigned former reviewer retained access'; end if;
 if private.po_has_case_assignment('submission_review','20000000-0000-0000-0000-000000000005') then raise exception 'FAIL: unresolved conflict did not block assignment'; end if;
end $$;
reset role;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',true);
set local role authenticated;
do $$ begin
 if not private.po_has_case_assignment('submission_review','20000000-0000-0000-0000-000000000004') then raise exception 'FAIL: replacement reviewer denied'; end if;
end $$;
reset role;
rollback;
\echo LOCAL_CASE_AUTHORIZATION_ADVERSARIAL_TESTS_PASSED
