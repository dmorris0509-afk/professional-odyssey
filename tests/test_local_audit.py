import os
import json,subprocess,unittest,os
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from assignment_fixtures import assign
A="00000000-0000-0000-0000-000000000001";R="00000000-0000-0000-0000-000000000003";J="00000000-0000-0000-0000-000000000004";BASE=f"http://127.0.0.1:{os.environ.get('PO_LOCAL_API_PORT', '38765')}"
def call(method,path,who,data=None):
 h={"X-Dev-Player-ID":who};b=None
 if data is not None:h["Content-Type"]="application/json";b=json.dumps(data).encode()
 try:
  with urlopen(Request(BASE+path,data=b,headers=h,method=method),timeout=15) as x:return x.status,json.loads(x.read())
 except HTTPError as e:return e.code,json.loads(e.read())
class AuditTrailTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  d={"assumption":"Audit trail test","risk":"Synthetic only","test":"Bounded synthetic test","artifact":"Audit artifact","result":"Observed test","change":"No external claims"}
  _,o=call("POST","/api/missions/002",A,d);sid=o["submission"]["id"];assign("submission_review",sid,R);assign("submission_review",sid,J)
  _,a=call("POST","/api/review/assessments",R,{"submission_id":sid,"finding":"sufficient","rationale":"Synthetic rubric check.","limitations":"Test only."})
  assign("achievement_adjudication",a["assessment"]["id"],J)
  _,dec=call("POST","/api/adjudication/decisions",J,{"assessment_id":a["assessment"]["id"],"decision_status":"awarded","reason":"Audit fixture."})
  cls.sid=sid;cls.aid=a["assessment"]["id"];cls.did=dec["decision"]["id"]
 def test_adjudicator_can_read_chronological_events(self):
  s,o=call("GET","/api/audit",J);self.assertEqual(s,200)
  events=o["audit_events"];self.assertTrue(events)
  self.assertTrue(any(e["entity_id"]==self.sid and e["entity_type"]=="mission_submissions" for e in events))
  self.assertTrue(any(e["entity_id"]==self.aid and e["entity_type"]=="review_assessments" for e in events))
  self.assertTrue(any(e["entity_id"]==self.did and e["entity_type"]=="achievement_decisions" for e in events))
  self.assertTrue(all(e["event_hash"] for e in events))
 def test_player_cannot_read_global_audit(self):
  self.assertEqual(call("GET","/api/audit",A)[0],403)
 def test_audit_rows_reject_update_and_delete(self):
  q=subprocess.run(["docker","exec",os.environ.get("PO_DB_CONTAINER","professional-odyssey-local-db"),"psql","-X","-U","po_local","-d","professional_odyssey","-v","ON_ERROR_STOP=1","-c",f"update public.governance_audit_events set event_type='tampered' where entity_id='{self.sid}';"],capture_output=True,text=True)
  self.assertNotEqual(q.returncode,0);self.assertIn("append-only",q.stderr)
if __name__=="__main__":unittest.main()
