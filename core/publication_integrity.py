"""Reusable publication-integrity verification for Hive Mind and all repositories."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
SCHEMA = "hive.publication-manifest/v1"
class PublicationIntegrityError(ValueError): pass
def sha256_bytes(data):
    if not isinstance(data, (bytes, bytearray)): raise PublicationIntegrityError("bytes required")
    return hashlib.sha256(bytes(data)).hexdigest()
def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())
def make_entry(path, *, commit_sha=None):
    p = Path(path)
    if not p.is_file(): raise PublicationIntegrityError("file not found: %s" % path)
    return {"path": str(path).replace("\\", "/"), "sha256": sha256_file(p), "size": p.stat().st_size, "commit_sha": commit_sha}
def build_manifest(files, *, commit_sha=None, metadata=None):
    entries = [make_entry(f, commit_sha=commit_sha) for f in files]
    return {"schema": SCHEMA, "version": 1, "commit_sha": commit_sha,
            "metadata": metadata or {}, "files": sorted(entries, key=lambda e: e["path"])}
def verify_bytes(expected_sha256, actual):
    actual_sha = sha256_bytes(actual)
    if actual_sha != expected_sha256:
        raise PublicationIntegrityError("publication byte mismatch: expected %s actual %s" % (expected_sha256, actual_sha))
    return True
def verify_manifest(manifest, *, root="."):
    if not isinstance(manifest, dict) or manifest.get("schema") != SCHEMA:
        raise PublicationIntegrityError("unsupported publication manifest")
    base = Path(root); results = []
    for entry in manifest.get("files", []):
        path = base / entry["path"]
        if not path.is_file():
            results.append({"path": entry["path"], "ok": False, "error": "missing"})
            continue
        raw = path.read_bytes()
        ok = len(raw) == entry.get("size") and sha256_bytes(raw) == entry.get("sha256")
        results.append({"path": entry["path"], "ok": ok, "sha256": sha256_bytes(raw), "size": len(raw)})
    return {"ok": all(r["ok"] for r in results) and bool(results), "files": results}
def verify_remote_source(expected_sha256, remote_bytes, *, expected_size=None):
    if expected_size is not None and len(remote_bytes) != expected_size:
        raise PublicationIntegrityError("publication size mismatch: expected %s actual %s" % (expected_size, len(remote_bytes)))
    return verify_bytes(expected_sha256, remote_bytes)
