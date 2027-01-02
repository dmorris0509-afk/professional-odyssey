import concurrent.futures, os, subprocess, uuid
container=os.environ.get('PO_DB_CONTAINER','professional-odyssey-local-db')
admin='00000000-0000-0000-0000-000000000005'
a='00000000-0000-0000-0000-000000000003'
b='00000000-0000-0000-0000-000000000002'
def psql(sql,check=True):
 p=subprocess.run(['docker','exec','-i',container,'psql','-X','-q','-A','-t','-v','ON_ERROR_STOP=1','-U','po_local','-d','professional_odyssey'],input=sql,text=True,capture_output=True)
 if check and p.returncode: raise RuntimeError(p.stderr or p.stdout)
 return p
marker=str(uuid.uuid4())
psql(f"insert into private.role_grants(user_id,role_name,granted_by,grant_reason) values ('{b}','reviewer','{admin}','race fixture') on conflict do nothing; insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot) values ('00000000-0000-0000-0000-000000000001','002','002-v1','002-r1',jsonb_build_object('fixture','{marker}')); ")
case=psql(f"select id from public.mission_submissions where content_snapshot->>'fixture'='{marker}';").stdout.strip()
if not case: raise RuntimeError('fixture missing')
def reassign(target):
 return psql(f"begin; select set_config('request.jwt.claim.sub','{admin}',true); set local role authenticated; select pg_sleep(.2); select private.po_reassign_case('submission_review','{case}','{target}','concurrent race'); commit;",False)
with concurrent.futures.ThreadPoolExecutor(2) as ex: rs=list(ex.map(reassign,[a,b]))
if any(x.returncode for x in rs): raise RuntimeError('reassignment race failed: '+' | '.join(x.stderr for x in rs))
active=psql(f"select count(*) from private.case_assignments where case_type='submission_review' and case_id='{case}' and status='active' and revoked_at is null;").stdout.strip()
if active!='1': raise RuntimeError('active assignments='+active)
psql(f"select set_config('request.jwt.claim.sub','{admin}',false); select private.po_reassign_case('submission_review','{case}','{a}','conflict race fixture');")
def declare(_):
 return psql(f"begin; select set_config('request.jwt.claim.sub','{a}',true); set local role authenticated; select pg_sleep(.2); select private.po_declare_conflict('submission_review','{case}','conflict_declared','concurrent duplicate declaration'); commit;",False)
with concurrent.futures.ThreadPoolExecutor(2) as ex: rs=list(ex.map(declare,[1,2]))
if sum(x.returncode==0 for x in rs)!=1: raise RuntimeError('duplicate declaration race did not reject exactly one: '+' | '.join(x.stderr for x in rs))
unresolved=psql(f"select count(*) from private.conflict_declarations where case_type='submission_review' and case_id='{case}' and user_id='{a}' and resolved_at is null;").stdout.strip()
if unresolved!='1': raise RuntimeError('unresolved declarations='+unresolved)
print('LOCAL_CONCURRENT_REASSIGNMENT_TEST_PASSED: one active assignment')
print('LOCAL_CONCURRENT_CONFLICT_DECLARATION_TEST_PASSED: one unresolved declaration')
