"""Loopback-only development API. X-Dev-Player-ID is NOT authentication."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import os
import re
import subprocess
import uuid

HOST = "127.0.0.1"
PORT = int(os.environ.get("PO_LOCAL_API_PORT", "38765"))
DB_CONTAINER = "professional-odyssey-local-db"
DB_NAME = "professional_odyssey"
DB_USER = "po_local"
MISSIONS = {
    "001": {"version": "001-v1", "rubric": "001-r1", "fields": ["strategy", "reasoning", "allocation", "objective", "trigger"], "status": "structural_submission_only"},
    "002": {"version": "002-v1", "rubric": "002-r1", "fields": ["assumption", "risk", "test", "artifact", "result", "change"], "status": "awaiting_scoped_human_review"},
}


def psql(sql, variables):
    cmd = ["docker", "exec", "-i", DB_CONTAINER, "psql", "-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-U", DB_USER, "-d", DB_NAME]
    for key, value in variables.items():
        cmd.extend(["-v", f"{key}={value}"])
    result = subprocess.run(cmd, input=sql, text=True, capture_output=True, timeout=8)
    if result.returncode:
        raise RuntimeError("database operation failed")
    return result.stdout.strip()


class Handler(BaseHTTPRequestHandler):
    server_version = "ProfessionalOdysseyLocal/0.1"

    def send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def identity(self):
        raw = self.headers.get("X-Dev-Player-ID", "")
        try:
            player = str(uuid.UUID(raw))
            return player if player in {
                "00000000-0000-0000-0000-000000000001",
                "00000000-0000-0000-0000-000000000002",
                "00000000-0000-0000-0000-000000000003",
            } else None
        except (ValueError, AttributeError):
            return None

    def do_GET(self):
        if self.path in {"/", "/reviewer"}:
            filename = "local_reviewer.html" if self.path == "/reviewer" else "local_player.html"
            page = Path(__file__).with_name(filename).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(page)
            return
        player = self.identity()
        if not player:
            return self.send_json(400, {"error": "valid_local_dev_player_id_required"})
        if self.path == "/api/review/submissions":
            if player != "00000000-0000-0000-0000-000000000003":
                return self.send_json(403, {"error": "local_reviewer_identity_required"})
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',s.id,'player_id',s.player_id,'mission_id',s.mission_id,'mission_version',s.mission_version,'rubric_version',s.rubric_version,'content_snapshot',s.content_snapshot,'submitted_at',s.submitted_at) order by s.submitted_at),'[]'::json)::text
from public.mission_submissions s where s.mission_id='002'
and not exists (select 1 from public.review_assessments a where a.submission_id=s.id);
commit;"""
            try:
                rows = psql(sql, {"player_id": player})
                return self.send_json(200, {"mode": "local_simulation_only", "review_queue": json.loads(rows or "[]")})
            except Exception:
                return self.send_json(500, {"error": "local_database_error"})
        if self.path != "/api/submissions":
            return self.send_json(404, {"error": "not_found"})
        sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',id,'mission_id',mission_id,'mission_version',mission_version,'status',status,'submitted_at',submitted_at) order by submitted_at desc),'[]'::json)::text from public.mission_submissions;
commit;"""
        try:
            rows = psql(sql, {"player_id": player})
            return self.send_json(200, {"mode": "local_simulation_only", "submissions": json.loads(rows or "[]")})
        except Exception:
            return self.send_json(500, {"error": "local_database_error"})

    def do_POST(self):
        if self.path == "/api/review/assessments":
            player = self.identity()
            reviewer = "00000000-0000-0000-0000-000000000003"
            if player != reviewer:
                return self.send_json(403, {"error": "local_reviewer_identity_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 2 or length > 12000:
                    return self.send_json(400, {"error": "invalid_body_size"})
                data = json.loads(self.rfile.read(length))
                required = {"submission_id", "finding", "rationale", "limitations"}
                if not isinstance(data, dict) or set(data) != required:
                    return self.send_json(400, {"error": "required_fields_mismatch"})
                if data["finding"] not in {"sufficient", "insufficient", "inconclusive"}:
                    return self.send_json(400, {"error": "invalid_finding"})
                if any(not isinstance(data[k], str) or not data[k].strip() or len(data[k]) > 8000 for k in required):
                    return self.send_json(400, {"error": "invalid_review_fields"})
                uuid.UUID(data["submission_id"])
                sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
insert into public.review_assessments(submission_id,reviewer_id,rubric_version,finding,rationale,limitations)
select s.id,auth.uid(),s.rubric_version,:'finding',:'rationale',:'limitations'
from public.mission_submissions s where s.id=:'submission_id' and s.mission_id='002'
returning json_build_object('id',id,'submission_id',submission_id,'finding',finding,'reviewed_at',reviewed_at)::text;
commit;"""
                receipt = psql(sql, {"player_id": player, "submission_id": data["submission_id"], "finding": data["finding"], "rationale": data["rationale"], "limitations": data["limitations"]})
                if not receipt:
                    return self.send_json(404, {"error": "mission_002_submission_not_found"})
                return self.send_json(201, {"mode": "local_simulation_only", "assessment": json.loads(receipt), "achievement_decision_created": False})
            except (ValueError, json.JSONDecodeError):
                return self.send_json(400, {"error": "invalid_json_or_submission_id"})
            except Exception:
                return self.send_json(500, {"error": "local_database_error"})
        match = re.fullmatch(r"/api/missions/(\d{3})", self.path)
        if not match:
            return self.send_json(404, {"error": "not_found"})
        player = self.identity()
        if not player:
            return self.send_json(400, {"error": "valid_local_dev_player_id_required"})
        mission_id = match.group(1)
        spec = MISSIONS.get(mission_id)
        if not spec:
            return self.send_json(404, {"error": "mission_not_in_mvp"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 20000:
                return self.send_json(400, {"error": "invalid_body_size"})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict) or set(data) != set(spec["fields"]):
                return self.send_json(400, {"error": "required_fields_mismatch", "required_fields": spec["fields"]})
            if any(not isinstance(data[k], str) or not data[k].strip() or len(data[k]) > 8000 for k in spec["fields"]):
                return self.send_json(400, {"error": "fields_must_be_nonempty_text_under_8000_chars"})
            payload = json.dumps(data, separators=(",", ":"))
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
insert into public.mission_submissions(player_id,mission_id,mission_version,rubric_version,content_snapshot)
values (auth.uid(), :'mission_id', :'mission_version', :'rubric_version', :'payload'::jsonb)
returning json_build_object('id',id,'mission_id',mission_id,'mission_version',mission_version,'status',status,'submitted_at',submitted_at)::text;
commit;"""
            receipt = psql(sql, {"player_id": player, "mission_id": mission_id, "mission_version": spec["version"], "rubric_version": spec["rubric"], "payload": payload})
            return self.send_json(201, {"mode": "local_simulation_only", "submission": json.loads(receipt), "exercise_status": spec["status"], "review_or_competence_claim": False})
        except (ValueError, json.JSONDecodeError):
            return self.send_json(400, {"error": "invalid_json"})
        except Exception:
            return self.send_json(500, {"error": "local_database_error"})

    def log_message(self, fmt, *args):
        print("[local-api] " + fmt % args, flush=True)


if __name__ == "__main__":
    print(f"LOCAL SIMULATION ONLY — listening on http://{HOST}:{PORT}", flush=True)
    print("X-Dev-Player-ID is a test identity header, not authentication.", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
