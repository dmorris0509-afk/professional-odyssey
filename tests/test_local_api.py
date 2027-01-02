"""Integration tests for the loopback-only API; require the local DB container."""
import json
import os
os.environ["PO_ENABLE_DEV_IDENTITY"] = "1"
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.local_api import Handler

PLAYER_A = "00000000-0000-0000-0000-000000000001"
PLAYER_B = "00000000-0000-0000-0000-000000000002"


class LocalApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, player=None, payload=None):
        headers = {}
        if player:
            headers["X-Dev-Player-ID"] = player
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        req = Request(self.base + path, data=body, headers=headers, method=method)
        try:
            with urlopen(req, timeout=12) as response:
                return response.status, json.loads(response.read())
        except HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_mission_001_persists_only_for_owner(self):
        data = {"strategy":"A", "reasoning":"B", "allocation":"C", "objective":"D", "trigger":"E"}
        status, result = self.request("POST", "/api/missions/001", PLAYER_A, data)
        self.assertEqual(status, 201)
        self.assertEqual(result["submission"]["mission_id"], "001")
        self.assertFalse(result["review_or_competence_claim"])
        status, other = self.request("GET", "/api/submissions", PLAYER_B)
        self.assertEqual(status, 200)
        self.assertFalse(any(x["id"] == result["submission"]["id"] for x in other["submissions"]))
        status, own = self.request("GET", "/api/submissions", PLAYER_A)
        self.assertTrue(any(x["id"] == result["submission"]["id"] for x in own["submissions"]))

    def test_mission_002_is_submission_not_award(self):
        data = {"assumption":"A", "risk":"B", "test":"C", "artifact":"D", "result":"E", "change":"F"}
        status, result = self.request("POST", "/api/missions/002", PLAYER_B, data)
        self.assertEqual(status, 201)
        self.assertEqual(result["exercise_status"], "awaiting_scoped_human_review")
        self.assertFalse(result["review_or_competence_claim"])

    def test_mission_003_rejected(self):
        status, result = self.request("POST", "/api/missions/003", PLAYER_A, {})
        self.assertEqual(status, 404)
        self.assertEqual(result["error"], "mission_not_in_mvp")

    def test_missing_identity_rejected(self):
        status, result = self.request("GET", "/api/submissions")
        self.assertEqual(status, 400)

    def test_payload_shape_enforced(self):
        status, result = self.request("POST", "/api/missions/001", PLAYER_A, {"strategy":"only one"})
        self.assertEqual(status, 400)
        self.assertEqual(result["error"], "required_fields_mismatch")


if __name__ == "__main__":
    unittest.main()
