import os
import json,unittest
from assignment_fixtures import assign
from urllib.request import Request,urlopen
from urllib.error import HTTPError
A="00000000-0000-0000-0000-000000000001";R="00000000-0000-0000-0000-000000000003";J="00000000-0000-0000-0000-000000000004";J2="00000000-0000-0000-0000-000000000005";BASE=f"http://127.0.0.1:{os.environ.get('PO_LOCAL_API_PORT', '38765')}"
def call(method,path,who,data=None):
 h={"X-Dev-Player-ID":who};b=None
 if data is not None:h["Content-Type"]="application/json";b=json.dumps(data).encode()
 try:
  with urlopen(Request(BASE+path,data=b,headers=h,method=method),timeout=15) as x:return x.status,json.loads(x.read())
 except HTTPError as e:return e.code,json.loads(e.read())
class AppealTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  d={"assumption":"Appeal test assumption","risk":"Appeal test risk","test":"Bounded synthetic test","artifact":"Synthetic artifact only","result":"Test result","change":"No external claims"}
  _,o=call("POST","/api/missions/002",A,d);sid=o["submission"]["id"]
  assign("submission_review",sid,R)
  _,a=call("POST","/api/review/assessments",R,{"submission_id":sid,"finding":"sufficient","rationale":"Synthetic review sufficient.","limitations":"Local test only."})
  assign("achievement_adjudication",a["assessment"]["id"],J)
  _,dec=call("POST","/api/adjudication/decisions",J,{"assessment_id":a["assessment"]["id"],"decision_status":"awarded","reason":"Test award."})
  cls.did=dec["decision"]["id"]
  s,o=call("POST","/api/appeals",A,{"decision_id":cls.did,"grounds":"The stated scope needs correction.","requested_outcome":"Correct the receipt scope."})
  if s != 201: raise AssertionError(o)
  cls.appeal_id=o["appeal"]["id"]
  import subprocess
  subprocess.run(["docker","exec",os.environ.get("PO_DB_CONTAINER","professional-odyssey-local-db"),"psql","-X","-v","ON_ERROR_STOP=1","-U","po_local","-d","professional_odyssey","-c",f"insert into private.role_grants(user_id,role_name,granted_by,grant_reason) values ('{J2}','adjudicator','{J}','independent appeal reviewer test') on conflict do nothing"],check=True,capture_output=True,text=True)
  assign("appeal_review",cls.appeal_id,J2)
 def test_original_adjudicator_cannot_be_assigned_to_appeal(self):
  import subprocess
  sql=f"insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason) values ('appeal_review','{self.appeal_id}','{J}','{J2}','negative independence test')"
  result=subprocess.run(["docker","exec",os.environ.get("PO_DB_CONTAINER","professional-odyssey-local-db"),"psql","-X","-v","ON_ERROR_STOP=1","-U","po_local","-d","professional_odyssey","-c",sql],capture_output=True,text=True)
  self.assertNotEqual(result.returncode,0)
 def test_player_can_appeal_owned_decision(self):
  s,o=call("GET","/api/appeals",A)
  self.assertEqual(s,200);self.assertTrue(any(x["id"]==self.appeal_id for x in o["appeals"]))
 def test_adjudicator_can_review_and_append_correction(self):
  s,q=call("GET","/api/adjudication/appeals",J2);self.assertEqual(s,200)
  appeal=next(x for x in q["appeals"] if x["id"]==self.appeal_id)
  s,o=call("POST","/api/adjudication/appeal-reviews",J2,{"appeal_id":appeal["id"],"outcome":"corrected","rationale":"Corrected scope after appeal review.","corrected_decision_status":"awarded","corrected_scope":"Narrowed to artifact review only.","corrected_exclusions":"No competence or market outcome claim."})
  self.assertEqual(s,201,o);self.assertTrue(o["original_decision_preserved"]);self.assertIsNotNone(o["appeal_review"]["correction"])
 def test_player_cannot_review_appeal(self):
  s,_=call("POST","/api/adjudication/appeal-reviews",A,{"appeal_id":"00000000-0000-0000-0000-000000000099","outcome":"upheld","rationale":"No","corrected_decision_status":"","corrected_scope":"","corrected_exclusions":""})
  self.assertEqual(s,403)
if __name__=="__main__":unittest.main()
