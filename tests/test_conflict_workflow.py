import json, os, subprocess, unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from uuid import uuid4
from assignment_fixtures import assign
BASE=f"http://127.0.0.1:{os.environ.get('PO_LOCAL_API_PORT','38765')}"
A="00000000-0000-0000-0000-000000000001"
B="00000000-0000-0000-0000-000000000002"
R="00000000-0000-0000-0000-000000000003"
J="00000000-0000-0000-0000-000000000004"
ADMIN="00000000-0000-0000-0000-000000000005"
CONTAINER=os.environ.get("PO_DB_CONTAINER","professional-odyssey-local-db")
def call(method,path,who,data=None):
 h={"X-Dev-Player-ID":who}; body=None
 if data is not None:h["Content-Type"]="application/json";body=json.dumps(data).encode()
 try:
  with urlopen(Request(BASE+path,data=body,headers=h,method=method),timeout=15) as x:return x.status,json.loads(x.read())
 except HTTPError as e:return e.code,json.loads(e.read())
def db(sql):
 subprocess.run(["docker","exec",CONTAINER,"psql","-X","-v","ON_ERROR_STOP=1","-U","po_local","-d","professional_odyssey","-c",sql],check=True,capture_output=True,text=True)
class ConflictWorkflowTests(unittest.TestCase):
 def test_conflict_declaration_resolution_and_reassignment(self):
  data={"assumption":"test","risk":"test","test":"test","artifact":"synthetic","result":"test","change":"test"}
  status,out=call("POST","/api/missions/002",A,data);self.assertEqual(status,201)
  sid=out["submission"]["id"];assign("submission_review",sid,R)
  db(f"insert into private.role_grants(user_id,role_name,granted_by,grant_reason) values ('{B}','reviewer','{ADMIN}','test replacement reviewer') on conflict do nothing")
  status,out=call("POST","/api/conflicts/declarations",R,{"case_type":"submission_review","case_id":sid,"conflict_status":"conflict_declared","declaration":"Synthetic test conflict"})
  self.assertEqual(status,201);did=out["declaration"]["id"];self.assertTrue(out["assignment_access_blocked"])
  status,out=call("POST","/api/admin/conflicts/resolve",ADMIN,{"declaration_id":did,"resolution":"Conflict reviewed; reassignment is still required."})
  self.assertEqual(status,200);self.assertTrue(out["reassignment_required"])
  status,out=call("POST","/api/admin/assignments/reassign",ADMIN,{"case_type":"submission_review","case_id":sid,"new_assignee_user_id":B,"reason":"Independent replacement after conflict review"})
  self.assertEqual(status,201);self.assertTrue(out["old_assignments_revoked"])
  db(f"begin; select set_config('request.jwt.claim.sub','{R}',true); set local role authenticated; do $$ begin if private.po_has_case_assignment('submission_review','{sid}') then raise exception 'former conflicted reviewer retained access'; end if; end $$; reset role; select set_config('request.jwt.claim.sub','{B}',true); set local role authenticated; do $$ begin if not private.po_has_case_assignment('submission_review','{sid}') then raise exception 'replacement reviewer denied'; end if; end $$; rollback;")
 def test_none_declared_cannot_create_conflict_record(self):
  data={"assumption":"test","risk":"test","test":"test","artifact":"synthetic","result":"test","change":"test"}
  status,out=call("POST","/api/missions/002",A,data);self.assertEqual(status,201)
  sid=out["submission"]["id"];assign("submission_review",sid,R)
  payload={"case_type":"submission_review","case_id":sid,"conflict_status":"none_declared","declaration":"No conflict"}
  self.assertEqual(call("POST","/api/conflicts/declarations",R,payload)[0],400)

 def test_unassigned_reviewer_cannot_declare_conflict(self):
  payload={"case_type":"submission_review","case_id":str(uuid4()),"conflict_status":"conflict_declared","declaration":"Synthetic conflict"}
  self.assertEqual(call("POST","/api/conflicts/declarations",R,payload)[0],409)

 def test_non_role_user_cannot_be_reassigned(self):
  payload={"case_type":"submission_review","case_id":str(uuid4()),"new_assignee_user_id":A,"reason":"Synthetic invalid assignment"}
  self.assertEqual(call("POST","/api/admin/assignments/reassign",ADMIN,payload)[0],409)

 def test_get_cannot_mutate_conflict_workflow(self):
  payload={"case_type":"submission_review","case_id":str(uuid4()),"conflict_status":"conflict_declared","declaration":"GET must not mutate"}
  self.assertEqual(call("GET","/api/conflicts/declarations",R,payload)[0],404)

 def test_non_admin_cannot_resolve_or_reassign(self):
  self.assertEqual(call("POST","/api/admin/conflicts/resolve",R,{"declaration_id":str(uuid4()),"resolution":"not authorized"})[0],403)
  self.assertEqual(call("POST","/api/admin/assignments/reassign",J,{"case_type":"submission_review","case_id":str(uuid4()),"new_assignee_user_id":B,"reason":"not authorized"})[0],403)
if __name__=="__main__":unittest.main()
