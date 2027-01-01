import copy, hashlib, json, sys, threading, unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.local_api import Handler
from app.export_package import canonical_bytes
from scripts.verify_export import verify

A="00000000-0000-0000-0000-000000000001"
B="00000000-0000-0000-0000-000000000002"
J="00000000-0000-0000-0000-000000000004"

class ExportTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
  cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
  cls.base=f"http://127.0.0.1:{cls.server.server_port}"
  data={"strategy":"Export isolation fixture A","reasoning":"Synthetic only","allocation":"No actual funds","objective":"Test package export","trigger":"Test complete"}
  req=Request(cls.base+"/api/missions/001",data=json.dumps(data).encode(),headers={"Content-Type":"application/json","X-Dev-Player-ID":A},method="POST")
  with urlopen(req) as response: cls.sid=json.loads(response.read())["submission"]["id"]
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=2)
 def call(self,path,who):
  req=Request(self.base+path,headers={"X-Dev-Player-ID":who})
  try:
   with urlopen(req) as r:return r.status,json.loads(r.read())
  except HTTPError as e:return e.code,json.loads(e.read())
 def test_player_export_contains_own_full_submission_and_not_other_player(self):
  status,doc=self.call("/api/export/player",A);self.assertEqual(status,200)
  records=doc["payload"]["records"]
  self.assertTrue(any(x["id"]==self.sid for x in records["submissions"]))
  self.assertTrue(all(x.get("player_id",A)==A for x in records["submissions"]))
  _,other=self.call("/api/export/player",B)
  self.assertFalse(any(x["id"]==self.sid for x in other["payload"]["records"]["submissions"]))
  self.assertNotIn("content_snapshot",json.dumps(doc["payload"]["records"].get("assessments",[])))
 def test_audit_export_is_adjudicator_only_and_omits_private_details(self):
  self.assertEqual(self.call("/api/export/audit",A)[0],403)
  status,doc=self.call("/api/export/audit",J);self.assertEqual(status,200)
  events=doc["payload"]["records"]["audit_event_metadata"]
  self.assertTrue(events)
  self.assertNotIn("details",events[0])
 def test_manifest_verifies_and_detects_tampering(self):
  _,doc=self.call("/api/export/player",A)
  self.assertEqual(doc["manifest"]["payload_sha256"],hashlib.sha256(canonical_bytes(doc["payload"])).hexdigest())
  import tempfile
  with tempfile.NamedTemporaryFile("w+",encoding="utf-8") as f:
   json.dump(doc,f);f.flush();self.assertTrue(verify(f.name)["valid"])
   doc["payload"]["records"]["submissions"][0]["status"]="tampered"
   f.seek(0);f.truncate();json.dump(doc,f);f.flush()
   with self.assertRaisesRegex(ValueError,"payload_hash_mismatch"):verify(f.name)

if __name__=="__main__":unittest.main()
