\set ON_ERROR_STOP on
begin;
delete from public.decision_corrections;
delete from public.appeal_reviews;
delete from public.achievement_appeals;
delete from public.achievement_decisions where player_id in ('00000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000002');
delete from public.review_assessments where reviewer_id in ('00000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000003');
delete from public.mission_submissions where player_id in ('00000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000002');
insert into auth.users(id) values
 ('00000000-0000-0000-0000-000000000001'),
 ('00000000-0000-0000-0000-000000000002'),
 ('00000000-0000-0000-0000-000000000003'),
 ('00000000-0000-0000-0000-000000000004') on conflict do nothing;
insert into public.profiles(id,display_name) values
 ('00000000-0000-0000-0000-000000000001','Player A'),
 ('00000000-0000-0000-0000-000000000002','Player B') on conflict do nothing;
insert into private.governance_roles(user_id,role_name,granted_by) values
 ('00000000-0000-0000-0000-000000000003','reviewer','00000000-0000-0000-0000-000000000003'),
 ('00000000-0000-0000-0000-000000000004','adjudicator','00000000-0000-0000-0000-000000000004') on conflict do nothing;

select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
set local role authenticated;
do $$ begin
 if (select count(*) from public.profiles) <> 1 or (select count(*) from public.profiles where display_name='Local Player A') <> 1 then raise exception 'FAIL: Player A profile isolation'; end if;
end $$;
insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot)
 values ('00000000-0000-0000-0000-000000000001','001','001-v1','001-r1','{"objective":"player-a"}');
do $$ begin
 if (select count(*) from public.mission_submissions) <> 1 then raise exception 'FAIL: own submission missing'; end if;
 begin
  insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot) values ('00000000-0000-0000-0000-000000000002','002','002-v1','002-r1','{"test":"spoof"}');
  raise exception 'FAIL: cross-owner insert allowed';
 exception when insufficient_privilege then null; end;
 begin
  insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot) values ('00000000-0000-0000-0000-000000000001','003','003-v1','003-r1','{}');
  raise exception 'FAIL: mission 003 allowed';
 exception when check_violation then null; end;
 begin
  update public.mission_submissions set content_snapshot='{"tampered":true}' where player_id=auth.uid();
  raise exception 'FAIL: submission update allowed';
 exception when insufficient_privilege then null; end;
 begin
  delete from public.mission_submissions where player_id=auth.uid();
  raise exception 'FAIL: submission delete allowed';
 exception when insufficient_privilege then null; end;
 begin
  insert into public.review_assessments(submission_id,reviewer_id,rubric_version,finding,rationale) select id,auth.uid(),'001-r1','sufficient','self review' from public.mission_submissions where player_id=auth.uid();
  raise exception 'FAIL: player inserted review';
 exception when insufficient_privilege then null; end;
 begin
  insert into private.governance_roles(user_id,role_name) values (auth.uid(),'reviewer');
  raise exception 'FAIL: player assigned reviewer role';
 exception when insufficient_privilege then null; end;
end $$;
reset role;

select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',true);
set local role authenticated;
do $$ begin
 if (select count(*) from public.profiles) <> 1 or (select count(*) from public.profiles where display_name='Local Player B') <> 1 then raise exception 'FAIL: Player B profile isolation'; end if;
 if (select count(*) from public.mission_submissions) <> 0 then raise exception 'FAIL: Player B read Player A submission'; end if;
end $$;
reset role;

select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',true);
set local role authenticated;
do $$ begin
 if (select count(*) from private.governance_roles where role_name='reviewer') <> 1 then raise exception 'FAIL: reviewer role visibility'; end if;
 if (select count(*) from public.review_assessments) <> 0 then raise exception 'FAIL: unexpected assessment visibility'; end if;
end $$;
reset role;
rollback;
\echo LOCAL_RLS_SECURITY_TESTS_PASSED
