"""Loopback-only development API. X-Dev-Player-ID is NOT authentication."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import os
import re
import subprocess
import uuid
from app.export_package import package

HOST = "127.0.0.1"
PORT = int(os.environ.get("PO_LOCAL_API_PORT", "38765"))
DB_CONTAINER = os.environ.get("PO_DB_CONTAINER", "professional-odyssey-local-db")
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
        raise RuntimeError(result.stderr.strip() or "database operation failed")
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
                "00000000-0000-0000-0000-000000000004",
                "00000000-0000-0000-0000-000000000005",
            } else None
        except (ValueError, AttributeError):
            return None

    def do_GET(self):
        if self.path in {"/", "/reviewer", "/adjudicator", "/admin"}:
            filename = "local_reviewer.html" if self.path == "/reviewer" else ("local_adjudicator.html" if self.path == "/adjudicator" else ("local_admin.html" if self.path == "/admin" else "local_player.html"))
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
        if self.path == "/api/conflicts":
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',c.id,'case_type',c.case_type,'case_id',c.case_id,'conflict_status',c.conflict_status,'declaration',c.declaration,'declared_at',c.declared_at,'reviewed_by',c.reviewed_by,'resolution',c.resolution,'resolved_at',c.resolved_at) order by c.declared_at desc),'[]'::json)::text from private.conflict_declarations c;
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"mode":"local_simulation_only","conflicts":json.loads(rows or "[]")})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/admin/assignments":
            if player!="00000000-0000-0000-0000-000000000005":return self.send_json(403,{"error":"local_admin_identity_required"})
            sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',a.id,'case_type',a.case_type,'case_id',a.case_id,'assignee_user_id',a.assignee_user_id,'assigned_by',a.assigned_by,'assignment_reason',a.assignment_reason,'assigned_at',a.assigned_at,'valid_until',a.valid_until,'status',a.status,'revoked_at',a.revoked_at,'revocation_reason',a.revocation_reason) order by a.assigned_at desc),'[]'::json)::text from private.case_assignments a;
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"mode":"local_simulation_only","assignments":json.loads(rows or "[]")})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/export/player":
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select json_build_object(
 'profile', (select json_build_object('id',p.id,'display_name',p.display_name,'created_at',p.created_at) from public.profiles p where p.id=auth.uid()),
 'submissions', coalesce((select json_agg(json_build_object('id',s.id,'mission_id',s.mission_id,'mission_version',s.mission_version,'rubric_version',s.rubric_version,'content_snapshot',s.content_snapshot,'status',s.status,'submitted_at',s.submitted_at) order by s.submitted_at) from public.mission_submissions s),'[]'::json),
 'assessments', coalesce((select json_agg(json_build_object('id',a.id,'submission_id',a.submission_id,'rubric_version',a.rubric_version,'finding',a.finding,'rationale',a.rationale,'limitations',a.limitations,'reviewed_at',a.reviewed_at) order by a.reviewed_at) from public.review_assessments a join public.mission_submissions s on s.id=a.submission_id where s.player_id=auth.uid()),'[]'::json),
 'decisions', coalesce((select json_agg(json_build_object('id',d.id,'submission_id',d.submission_id,'assessment_id',d.assessment_id,'achievement_code',d.achievement_code,'receipt_version',d.receipt_version,'scope',d.scope,'exclusions',d.exclusions,'decision_status',d.decision_status,'workflow_status',d.workflow_status,'reason',d.reason,'decided_at',d.decided_at) order by d.decided_at) from public.achievement_decisions d where d.player_id=auth.uid()),'[]'::json),
 'appeals', coalesce((select json_agg(json_build_object('id',a.id,'decision_id',a.decision_id,'grounds',a.grounds,'requested_outcome',a.requested_outcome,'submitted_at',a.submitted_at,'review',(select json_build_object('outcome',r.outcome,'rationale',r.rationale,'reviewed_at',r.reviewed_at) from public.appeal_reviews r where r.appeal_id=a.id)) order by a.submitted_at) from public.achievement_appeals a where a.player_id=auth.uid()),'[]'::json),
 'corrections', coalesce((select json_agg(json_build_object('id',c.id,'original_decision_id',c.original_decision_id,'corrected_decision_status',c.corrected_decision_status,'corrected_scope',c.corrected_scope,'corrected_exclusions',c.corrected_exclusions,'reason',c.reason,'corrected_at',c.corrected_at) order by c.corrected_at) from public.decision_corrections c join public.achievement_decisions d on d.id=c.original_decision_id where d.player_id=auth.uid()),'[]'::json)
)::text;
commit;"""
            try:
                records = json.loads(psql(sql, {"player_id": player}) or "{}")
                return self.send_json(200, package("player_portable_record", player, records))
            except Exception:
                return self.send_json(500, {"error": "local_database_error"})
        if self.path == "/api/export/audit":
            if player != "00000000-0000-0000-0000-000000000004":
                return self.send_json(403, {"error": "local_adjudicator_identity_required"})
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('event_id',event_id,'entity_type',entity_type,'entity_id',entity_id,'event_type',event_type,'actor_id',actor_id,'occurred_at',occurred_at,'previous_event_hash',previous_event_hash,'event_hash',event_hash) order by occurred_at,event_id),'[]'::json)::text from public.governance_audit_events;
commit;"""
            try:
                records = {"audit_event_metadata": json.loads(psql(sql, {"player_id": player}) or "[]")}
                return self.send_json(200, package("adjudicator_audit_metadata", "governance_scope", records))
            except Exception:
                return self.send_json(500, {"error": "local_database_error"})
        if self.path == "/api/audit":
            if player != "00000000-0000-0000-0000-000000000004":
                return self.send_json(403, {"error":"local_adjudicator_identity_required"})
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('event_id',event_id,'entity_type',entity_type,'entity_id',entity_id,'event_type',event_type,'actor_id',actor_id,'occurred_at',occurred_at,'details',details,'previous_event_hash',previous_event_hash,'event_hash',event_hash) order by occurred_at,event_id),'[]'::json)::text from public.governance_audit_events;
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"mode":"local_simulation_only","audit_events":json.loads(rows or "[]")})
            except Exception:
                return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/conflicts/declarations":
            actor=self.identity()
            if actor not in {"00000000-0000-0000-0000-000000000003","00000000-0000-0000-0000-000000000004"}:return self.send_json(403,{"error":"privileged_local_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>8000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                required={"case_type","case_id","conflict_status","declaration"}
                if not isinstance(data,dict) or set(data)!=required:return self.send_json(400,{"error":"required_fields_mismatch"})
                if data["case_type"] not in {"submission_review","achievement_adjudication","appeal_review"} or data["conflict_status"] not in {"none_declared","conflict_declared","review_required"}:return self.send_json(400,{"error":"invalid_conflict_fields"})
                if not isinstance(data["declaration"],str) or not data["declaration"].strip() or len(data["declaration"])>4000:return self.send_json(400,{"error":"invalid_declaration"})
                case_id=str(uuid.UUID(data["case_id"]))
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select private.po_declare_conflict(:'case_type',:'case_id'::uuid,:'conflict_status',:'declaration')::text;
commit;"""
                out=psql(sql,{"player_id":actor,"case_type":data["case_type"],"case_id":case_id,"conflict_status":data["conflict_status"],"declaration":data["declaration"]})
                return self.send_json(201,{"declaration":json.loads(out),"assignment_access_blocked":data["conflict_status"] in {"conflict_declared","review_required"}})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_case_id"})
            except Exception:
                return self.send_json(409,{"error":"declaration_rejected_by_policy"})
        if self.path == "/api/admin/conflicts/resolve":
            actor=self.identity()
            if actor!="00000000-0000-0000-0000-000000000005":return self.send_json(403,{"error":"local_admin_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>8000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict) or set(data)!={"declaration_id","resolution"}:return self.send_json(400,{"error":"required_fields_mismatch"})
                if not isinstance(data["resolution"],str) or not data["resolution"].strip() or len(data["resolution"])>2000:return self.send_json(400,{"error":"invalid_resolution"})
                did=str(uuid.UUID(data["declaration_id"]))
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select private.po_resolve_conflict(:'declaration_id'::uuid,:'resolution')::text;
commit;"""
                out=psql(sql,{"player_id":actor,"declaration_id":did,"resolution":data["resolution"]})
                if not out or out=="":return self.send_json(404,{"error":"unresolved_declaration_not_found"})
                return self.send_json(200,{"resolution":json.loads(out),"reassignment_required":True})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_declaration_id"})
            except Exception:
                return self.send_json(409,{"error":"resolution_rejected_by_policy"})
        if self.path == "/api/admin/assignments/reassign":
            actor=self.identity()
            if actor!="00000000-0000-0000-0000-000000000005":return self.send_json(403,{"error":"local_admin_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>8000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict) or set(data)!={"case_type","case_id","new_assignee_user_id","reason"}:return self.send_json(400,{"error":"required_fields_mismatch"})
                if data["case_type"] not in {"submission_review","achievement_adjudication","appeal_review"}:return self.send_json(400,{"error":"invalid_case_type"})
                if not isinstance(data["reason"],str) or not data["reason"].strip() or len(data["reason"])>2000:return self.send_json(400,{"error":"invalid_reason"})
                case_id=str(uuid.UUID(data["case_id"]));new_assignee=str(uuid.UUID(data["new_assignee_user_id"]))
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select private.po_reassign_case(:'case_type',:'case_id'::uuid,:'new_assignee'::uuid,:'reason')::text;
commit;"""
                out=psql(sql,{"player_id":actor,"case_type":data["case_type"],"case_id":case_id,"new_assignee":new_assignee,"reason":data["reason"]})
                result=json.loads(out)
                return self.send_json(201,{"reassignment":result,"old_assignments_revoked":True})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_identifier"})
            except Exception:return self.send_json(409,{"error":"reassignment_rejected_by_policy"})
        if self.path == "/api/appeals":
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',a.id,'decision_id',a.decision_id,'grounds',a.grounds,'requested_outcome',a.requested_outcome,'submitted_at',a.submitted_at,'review',(
 select json_build_object('outcome',r.outcome,'rationale',r.rationale,'reviewed_at',r.reviewed_at)
 from public.appeal_reviews r where r.appeal_id=a.id
)) order by a.submitted_at desc),'[]'::json)::text
from public.achievement_appeals a;
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"appeals":json.loads(rows or "[]")})
            except Exception:
                return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/adjudication/appeals":
            if player!="00000000-0000-0000-0000-000000000004":return self.send_json(403,{"error":"local_adjudicator_identity_required"})
            sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',a.id,'decision_id',a.decision_id,'player_id',a.player_id,'grounds',a.grounds,'requested_outcome',a.requested_outcome,'submitted_at',a.submitted_at) order by a.submitted_at),'[]'::json)::text
from public.achievement_appeals a where not exists(select 1 from public.appeal_reviews r where r.appeal_id=a.id);
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"appeals":json.loads(rows or "[]")})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/adjudication/assessments":
            if player != "00000000-0000-0000-0000-000000000004":
                return self.send_json(403, {"error": "local_adjudicator_identity_required"})
            sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('assessment_id',a.id,'submission_id',a.submission_id,'player_id',s.player_id,'finding',a.finding,'rationale',a.rationale,'limitations',a.limitations,'rubric_version',a.rubric_version,'reviewed_at',a.reviewed_at) order by a.reviewed_at),'[]'::json)::text
from public.review_assessments a join public.mission_submissions s on s.id=a.submission_id
where a.finding in ('sufficient','insufficient','inconclusive')
and not exists(select 1 from public.achievement_decisions d where d.assessment_id=a.id);
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"mode":"local_simulation_only","adjudication_queue":json.loads(rows or "[]")})
            except Exception:
                return self.send_json(500,{"error":"local_database_error"})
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
        if self.path == "/api/decisions":
            sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',d.id,'decision_status',d.decision_status,'scope',d.scope,'exclusions',d.exclusions,'reason',d.reason,'decided_at',d.decided_at,'appealed',exists(select 1 from public.achievement_appeals a where a.decision_id=d.id)) order by d.decided_at desc),'[]'::json)::text from public.achievement_decisions d;
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"decisions":json.loads(rows or "[]")})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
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
        if self.path == "/api/conflicts/declarations":
            actor=self.identity()
            if actor not in {"00000000-0000-0000-0000-000000000003","00000000-0000-0000-0000-000000000004"}:return self.send_json(403,{"error":"privileged_local_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>8000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                required={"case_type","case_id","conflict_status","declaration"}
                if not isinstance(data,dict) or set(data)!=required:return self.send_json(400,{"error":"required_fields_mismatch"})
                if data["case_type"] not in {"submission_review","achievement_adjudication","appeal_review"} or data["conflict_status"] not in {"none_declared","conflict_declared","review_required"}:return self.send_json(400,{"error":"invalid_conflict_fields"})
                if not isinstance(data["declaration"],str) or not data["declaration"].strip() or len(data["declaration"])>4000:return self.send_json(400,{"error":"invalid_declaration"})
                case_id=str(uuid.UUID(data["case_id"]))
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select private.po_declare_conflict(:'case_type',:'case_id'::uuid,:'conflict_status',:'declaration')::text;
commit;"""
                out=psql(sql,{"player_id":actor,"case_type":data["case_type"],"case_id":case_id,"conflict_status":data["conflict_status"],"declaration":data["declaration"]})
                if not out:return self.send_json(409,{"error":"declaration_rejected_by_policy"})
                return self.send_json(201,{"declaration":json.loads(out),"assignment_access_blocked":data["conflict_status"] in {"conflict_declared","review_required"}})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_case_id"})
            except Exception:
                return self.send_json(409,{"error":"declaration_rejected_by_policy"})
        if self.path == "/api/admin/conflicts/resolve":
            actor=self.identity()
            if actor!="00000000-0000-0000-0000-000000000005":return self.send_json(403,{"error":"local_admin_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>8000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict) or set(data)!={"declaration_id","resolution"}:return self.send_json(400,{"error":"required_fields_mismatch"})
                if not isinstance(data["resolution"],str) or not data["resolution"].strip() or len(data["resolution"])>2000:return self.send_json(400,{"error":"invalid_resolution"})
                did=str(uuid.UUID(data["declaration_id"]))
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select private.po_resolve_conflict(:'declaration_id'::uuid,:'resolution')::text;
commit;"""
                out=psql(sql,{"player_id":actor,"declaration_id":did,"resolution":data["resolution"]})
                if not out:return self.send_json(404,{"error":"unresolved_declaration_not_found"})
                return self.send_json(200,{"resolution":json.loads(out),"reassignment_required":True})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_declaration_id"})
            except Exception:
                return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/admin/assignments/reassign":
            actor=self.identity()
            if actor!="00000000-0000-0000-0000-000000000005":return self.send_json(403,{"error":"local_admin_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>8000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict) or set(data)!={"case_type","case_id","new_assignee_user_id","reason"}:return self.send_json(400,{"error":"required_fields_mismatch"})
                if data["case_type"] not in {"submission_review","achievement_adjudication","appeal_review"}:return self.send_json(400,{"error":"invalid_case_type"})
                if not isinstance(data["reason"],str) or not data["reason"].strip() or len(data["reason"])>2000:return self.send_json(400,{"error":"invalid_reason"})
                case_id=str(uuid.UUID(data["case_id"])); new_assignee=str(uuid.UUID(data["new_assignee_user_id"]))
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select private.po_reassign_case(:'case_type',:'case_id'::uuid,:'new_assignee'::uuid,:'reason')::text;
commit;"""
                out=psql(sql,{"player_id":actor,"case_type":data["case_type"],"case_id":case_id,"new_assignee":new_assignee,"reason":data["reason"]})
                result=json.loads(out)
                if not result.get("new_assignment_id"):return self.send_json(409,{"error":"new_assignee_lacks_active_role_or_has_unresolved_conflict"})
                return self.send_json(201,{"reassignment":result,"old_assignments_revoked":True})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_identifier"})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/appeals":
            player=self.identity()
            if not player:
                return self.send_json(400,{"error":"valid_local_dev_player_id_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>12000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict) or set(data)!={"decision_id","grounds","requested_outcome"}:return self.send_json(400,{"error":"required_fields_mismatch"})
                if any(not isinstance(data[k],str) or not data[k].strip() or len(data[k])>8000 for k in data):return self.send_json(400,{"error":"invalid_appeal_fields"})
                uuid.UUID(data["decision_id"])
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
insert into public.achievement_appeals(decision_id,player_id,grounds,requested_outcome)
select id,auth.uid(),:'grounds',:'requested_outcome' from public.achievement_decisions
where id=:'decision_id' and player_id=auth.uid()
returning json_build_object('id',id,'decision_id',decision_id,'submitted_at',submitted_at)::text;
commit;"""
                result=psql(sql,{"player_id":player,"decision_id":data["decision_id"],"grounds":data["grounds"],"requested_outcome":data["requested_outcome"]})
                if not result:return self.send_json(404,{"error":"owned_decision_not_found"})
                return self.send_json(201,{"appeal":json.loads(result),"original_decision_unchanged":True})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_decision_id"})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/adjudication/appeals":
            player=self.identity()
            if player!="00000000-0000-0000-0000-000000000004":return self.send_json(403,{"error":"local_adjudicator_identity_required"})
            sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
select coalesce(json_agg(json_build_object('id',a.id,'decision_id',a.decision_id,'player_id',a.player_id,'grounds',a.grounds,'requested_outcome',a.requested_outcome,'submitted_at',a.submitted_at) order by a.submitted_at),'[]'::json)::text
from public.achievement_appeals a where not exists(select 1 from public.appeal_reviews r where r.appeal_id=a.id);
commit;"""
            try:
                rows=psql(sql,{"player_id":player})
                return self.send_json(200,{"appeals":json.loads(rows or "[]")})
            except Exception:return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/adjudication/appeal-reviews":
            player=self.identity()
            if player!="00000000-0000-0000-0000-000000000004":return self.send_json(403,{"error":"local_adjudicator_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>12000:return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                required={"appeal_id","outcome","rationale","corrected_decision_status","corrected_scope","corrected_exclusions"}
                if not isinstance(data,dict) or set(data)!=required:return self.send_json(400,{"error":"required_fields_mismatch"})
                if data["outcome"] not in {"upheld","reopened","corrected"}:return self.send_json(400,{"error":"invalid_appeal_outcome"})
                if data["outcome"]=="corrected" and data["corrected_decision_status"] not in {"awarded","not_awarded"}:return self.send_json(400,{"error":"corrected_status_required"})
                if any(not isinstance(data[k],str) or (data["outcome"]!="reopened" and not data[k].strip()) or len(data[k])>8000 for k in required if k!="appeal_id"):return self.send_json(400,{"error":"invalid_appeal_review_fields"})
                uuid.UUID(data["appeal_id"])
                sql=r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
insert into public.appeal_reviews(appeal_id,adjudicator_id,outcome,rationale)
select id,auth.uid(),:'outcome',:'rationale' from public.achievement_appeals where id=:'appeal_id'
returning id as review_id \gset
"""
                if data["outcome"]=="corrected":
                    sql += r"""insert into public.decision_corrections(appeal_review_id,original_decision_id,corrected_decision_status,corrected_scope,corrected_exclusions,reason)
select :'review_id',a.decision_id,:'corrected_decision_status',:'corrected_scope',:'corrected_exclusions',:'rationale'
from public.achievement_appeals a where a.id=:'appeal_id';
"""
                sql += r"""select json_build_object('appeal_review_id',:'review_id'::uuid,'appeal_id',:'appeal_id'::uuid,'outcome',:'outcome','correction',(select json_build_object('id',c.id,'original_decision_id',c.original_decision_id,'corrected_decision_status',c.corrected_decision_status) from public.decision_corrections c where c.appeal_review_id=:'review_id'))::text;
commit;"""
                result=psql(sql,{"player_id":player,"appeal_id":data["appeal_id"],"outcome":data["outcome"],"rationale":data["rationale"],"corrected_decision_status":data["corrected_decision_status"],"corrected_scope":data["corrected_scope"],"corrected_exclusions":data["corrected_exclusions"]})
                if not result:return self.send_json(404,{"error":"appeal_not_found_or_already_reviewed"})
                return self.send_json(201,{"appeal_review":json.loads(result),"original_decision_preserved":True})
            except (ValueError,json.JSONDecodeError):return self.send_json(400,{"error":"invalid_json_or_appeal_id"})
            except Exception:
                return self.send_json(500,{"error":"local_database_error"})
        if self.path == "/api/adjudication/decisions":
            player=self.identity()
            adjudicator="00000000-0000-0000-0000-000000000004"
            if player != adjudicator:
                return self.send_json(403,{"error":"local_adjudicator_identity_required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>12000:
                    return self.send_json(400,{"error":"invalid_body_size"})
                data=json.loads(self.rfile.read(length))
                required={"assessment_id","decision_status","reason"}
                if not isinstance(data,dict) or set(data)!=required:
                    return self.send_json(400,{"error":"required_fields_mismatch"})
                if data["decision_status"] not in {"awarded","not_awarded"}:
                    return self.send_json(400,{"error":"invalid_decision_status"})
                if not isinstance(data["assessment_id"],str) or not isinstance(data["reason"],str) or not data["reason"].strip() or len(data["reason"])>8000:
                    return self.send_json(400,{"error":"invalid_decision_fields"})
                uuid.UUID(data["assessment_id"])
                sql = r"""begin;
select set_config('request.jwt.claim.sub', :'player_id', true) \gset
set local role authenticated;
insert into public.achievement_decisions(submission_id,assessment_id,player_id,achievement_code,receipt_version,scope,exclusions,decision_status,decided_by,reason)
select a.submission_id,a.id,s.player_id,'ASSUMPTION_TEST_ARTIFACT_REVIEWED','receipt-v1',
'Scoped human review of the submitted Mission 002 artifact against rubric ' || a.rubric_version,
'Does not establish market demand, IP ownership, revenue, customer claims, business competence, or independently verified real-world outcomes.',
:'decision_status',auth.uid(),:'reason'
from public.review_assessments a join public.mission_submissions s on s.id=a.submission_id
where a.id=:'assessment_id'
and (:'decision_status' <> 'awarded' or a.finding='sufficient')
on conflict (assessment_id) do nothing
returning json_build_object('id',id,'assessment_id',assessment_id,'submission_id',submission_id,'decision_status',decision_status,'workflow_status',workflow_status,'achievement_code',achievement_code,'scope',scope,'exclusions',exclusions,'reason',reason,'decided_at',decided_at)::text;
commit;"""
                receipt=psql(sql,{"player_id":player,"assessment_id":data["assessment_id"],"decision_status":data["decision_status"],"reason":data["reason"]})
                if not receipt:
                    return self.send_json(409,{"error":"assessment_not_found_or_award_requires_sufficient_finding"})
                return self.send_json(201,{"mode":"local_simulation_only","decision":json.loads(receipt)})
            except (ValueError,json.JSONDecodeError):
                return self.send_json(400,{"error":"invalid_json_or_assessment_id"})
            except Exception:
                return self.send_json(500,{"error":"local_database_error"})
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
