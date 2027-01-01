#!/usr/bin/env python3
"""Verify a Professional Odyssey portable JSON export's SHA-256 integrity manifest."""
import hashlib
import json
import sys

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def verify(path):
    with open(path, encoding="utf-8") as stream:
        doc = json.load(stream)
    manifest = doc["manifest"]
    payload = doc["payload"]
    if manifest.get("algorithm") != "SHA-256":
        raise ValueError("unsupported_hash_algorithm")
    if manifest.get("schema_version") != payload.get("schema_version"):
        raise ValueError("schema_version_mismatch")
    actual = hashlib.sha256(canonical(payload)).hexdigest()
    if actual != manifest.get("payload_sha256"):
        raise ValueError("payload_hash_mismatch")
    return {"valid": True, "package_type": payload.get("package_type"), "schema_version": payload.get("schema_version"), "subject_id": payload.get("subject_id"), "record_sections": sorted(payload.get("records", {}).keys()), "assurance": payload.get("assurance", {})}

if __name__ == "__main__":
    try:
        result = verify(sys.argv[1])
        print(json.dumps(result, indent=2))
    except Exception as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2))
        sys.exit(1)
