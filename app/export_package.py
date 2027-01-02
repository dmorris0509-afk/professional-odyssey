"""Portable export helpers for the local simulation; hashes are integrity checks, not signatures."""
import hashlib
import json
from datetime import datetime, timezone

SCHEMA_VERSION = "po-export-1.0"

def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def package(kind, subject_id, records):
    payload = {
        "package_type": kind,
        "schema_version": SCHEMA_VERSION,
        "subject_id": subject_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "records": records,
        "assurance": {
            "environment": "local_development_simulation",
            "identity": "seeded X-Dev-Player-ID; not authenticated identity",
            "integrity": "SHA-256 manifest detects accidental or subsequent file changes; no issuer signature or external trust anchor",
            "limitations": [
                "Does not prove the identity of the subject, reviewer, or adjudicator.",
                "Does not independently verify real-world claims or outcomes.",
                "Does not certify competence, investment skill, business success, demand, IP ownership, or revenue."
            ]
        }
    }
    digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    return {"manifest": {"algorithm": "SHA-256", "payload_sha256": digest, "schema_version": SCHEMA_VERSION}, "payload": payload}
