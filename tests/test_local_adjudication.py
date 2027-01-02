import os
import json,unittest
from assignment_fixtures import assign
from urllib.request import Request,urlopen
from urllib.error import HTTPError
A="00000000-0000-0000-0000-000000000001"; R="00000000-0000-0000-0000-000000000003"; J="00000000-0000-0000-0000-000000000004"; BASE=f"http://127.0.0.1:{os.environ.get('PO_LOCAL_API_PORT', '38765')}"
def call(method,path,who,data=None):
 h={"X-Dev-Player-ID":who};b=None
 if data is not None:h["Content-Type"]="application/json";b=json.dumps(data).encode()
 try:
  with urlopen(Request(BASE+path,data=b,headers=h,method=method),timeout=15) as x:return x.status,json.loads(x.read())
 except HTTPError as e:return e.code,json.loads(e.read())
class AdjudicationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  d={"assumption":"A","risk":"B","test":"C","artifact":"synthetic test artifact","result":"D","change":"E"}
  _,o=call("POST","/api/missions/002",A,d); sid=o["submission"]["id"]
  assign("submission_review",sid,R)
  _,a=call("POST","/api/review/assessments",R,{"submission_id":sid,"finding":"sufficient","rationale":"Synthetic rubric check passed.","limitations":"Test fixture only."})
  cls.aid=a["assessment"]["id"]
  assign("achievement_adjudication",cls.aid,J)
 def test_player_cannot_adjudicate(self):
  self.assertEqual(call("POST","/api/adjudication/decisions",A,{"assessment_id":self.aid,"decision_status":"awarded","reason":"test"})[0],403)
 def test_00_adjudicator_queue(self):
  s,o=call("GET","/api/adjudication/assessments",J);self.assertEqual(s,200);self.assertTrue(any(x["assessment_id"]==self.aid for x in o["adjudication_queue"]))
 def test_adjudicator_can_award_scoped_receipt(self):
  s,o=call("POST","/api/adjudication/decisions",J,{"assessment_id":self.aid,"decision_status":"awarded","reason":"Scoped test award based on sufficient assessment."})
  self.assertEqual(s,201);self.assertEqual(o["decision"]["decision_status"],"awarded");self.assertIn("Does not establish market demand",o["decision"]["exclusions"])
 def test_duplicate_decision_blocked(self):
  s,o=call("POST","/api/adjudication/decisions",J,{"assessment_id":self.aid,"decision_status":"not_awarded","reason":"duplicate attempt"})
  self.assertEqual(s,409)
if __name__=="__main__":unittest.main()
