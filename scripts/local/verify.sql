\set ON_ERROR_STOP on
begin;
insert into auth.users(id) values
 ('00000000-0000-0000-0000-000000000001'),
 ('00000000-0000-0000-0000-000000000002'),
 ('00000000-0000-0000-0000-000000000003') on conflict do nothing;
insert into public.profiles(id,display_name) values
 ('00000000-0000-0000-0000-000000000001','Player A'),
 ('00000000-0000-0000-0000-000000000002','Player B') on conflict do nothing;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
set local role authenticated;
do $$ begin
 if (select count(*) from public.profiles) <> 1 then raise exception 'FAIL: player can see other profiles'; end if;
 if (select count(*) from public.profiles where display_name='Player A') <> 1 then raise exception 'FAIL: owner cannot see own profile'; end if;
end $$;
insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot)
 values ('00000000-0000-0000-0000-000000000001','001','001-v1','001-r1','{"objective":"test"}');
do $$ begin
 begin
  insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot)
   values ('00000000-0000-0000-0000-000000000002','001','001-v1','001-r1','{"objective":"spoof"}');
  raise exception 'FAIL: cross-owner insert was allowed';
 exception when insufficient_privilege then null; end;
 begin
  insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot)
   values ('00000000-0000-0000-0000-000000000001','003','003-v1','003-r1','{}');
  raise exception 'FAIL: mission 003 was allowed';
 exception when check_violation then null; end;
 begin
  insert into public.review_assessments(submission_id,reviewer_id,rubric_version,finding,rationale)
   select id,'00000000-0000-0000-0000-000000000001','001-r1','sufficient','self review'
   from public.mission_submissions where player_id=auth.uid();
  raise exception 'FAIL: player inserted review';
 exception when insufficient_privilege then null; end;
end $$;
reset role;
rollback;
\echo LOCAL_RLS_SMOKE_TESTS_PASSED
