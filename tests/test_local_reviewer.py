import os
import json
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4
from assignment_fixtures import assign

BASE=f"http://127.0.0.1:{os.environ.get('PO_LOCAL_API_PORT', '38765')}"
A="00000000-0000-0000-0000-000000000001"
B="00000000-0000-0000-0000-000000000002"
R="00000000-0000-0000-0000-000000000003"

def call(method,path,who,payload=None):
    headers={"X-Dev-Player-ID":who}
    body=None
    if payload is not None:
        headers["Content-Type"]="application/json"
        body=json.dumps(payload).encode()
    req=Request(BASE+path,data=body,headers=headers,method=method)
    try:
        with urlopen(req,timeout=15) as res:return res.status,json.loads(res.read())
    except HTTPError as e:return e.code,json.loads(e.read())

class ReviewerFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data={"assumption":"test assumption","risk":"material risk","test":"bounded test","artifact":"synthetic local test artifact","result":"observed result","change":"what changes"}
        status,out=call("POST","/api/missions/002",A,data)
        if status!=201:raise RuntimeError(out)
        cls.submission=out["submission"]["id"]
        assign("submission_review", cls.submission, R)

    def test_player_cannot_open_review_queue(self):
        self.assertEqual(call("GET","/api/review/submissions",A)[0],403)
        self.assertEqual(call("GET","/api/review/submissions",B)[0],403)

    def test_reviewer_can_open_queue(self):
        status,out=call("GET","/api/review/submissions",R)
        self.assertEqual(status,200)
        self.assertTrue(any(x["id"]==self.submission for x in out["review_queue"]))

    def test_player_cannot_submit_assessment(self):
        data={"submission_id":self.submission,"finding":"sufficient","rationale":"test","limitations":"synthetic"}
        self.assertEqual(call("POST","/api/review/assessments",A,data)[0],403)

    def test_reviewer_can_submit_assessment_without_award(self):
        data={"submission_id":self.submission,"finding":"inconclusive","rationale":"Synthetic test artifact only.","limitations":"No real-world evidence; test fixture."}
        status,out=call("POST","/api/review/assessments",R,data)
        self.assertEqual(status,201)
        self.assertFalse(out["achievement_decision_created"])
        self.assertEqual(out["assessment"]["finding"],"inconclusive")

    def test_invalid_finding_rejected(self):
        data={"submission_id":str(uuid4()),"finding":"awarded","rationale":"not a finding","limitations":"test"}
        self.assertEqual(call("POST","/api/review/assessments",R,data)[0],400)

if __name__=="__main__":unittest.main()
