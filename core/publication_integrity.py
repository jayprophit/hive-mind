"""Reusable publication-integrity manifests, provenance and verification."""
from __future__ import annotations
import hashlib, hmac, json, re
from pathlib import Path
SCHEMA = "hive.publication-manifest/v1"
class PublicationIntegrityError(ValueError): pass
_SHA = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
def sha256_bytes(data):
    if not isinstance(data, (bytes, bytearray)): raise PublicationIntegrityError("bytes required")
    return hashlib.sha256(bytes(data)).hexdigest()
def _relative(path):
    p = Path(path)
    if p.is_absolute() or ".." in p.parts or not p.parts or p.name in ("", "."):
        raise PublicationIntegrityError("manifest path must be repository-relative")
    return p.as_posix()
def _read(root, rel):
    base = Path(root).resolve()
    relp = Path(_relative(rel))
    target = (base / relp)
    # Reject symlinks in the target or any path component under root.
    cur = base
    for part in relp.parts:
        cur = cur / part
        if cur.is_symlink(): raise PublicationIntegrityError("symlinks are not permitted: %s" % rel)
    try: resolved = target.resolve(strict=True)
    except FileNotFoundError as exc: raise PublicationIntegrityError("file not found: %s" % rel) from exc
    if resolved != base and base not in resolved.parents: raise PublicationIntegrityError("path escapes repository root: %s" % rel)
    if not resolved.is_file(): raise PublicationIntegrityError("not a regular file: %s" % rel)
    return resolved.read_bytes()
def make_entry(path, *, root=".", commit_sha=None):
    rel = _relative(path); raw = _read(root, rel)
    if commit_sha is not None and not _COMMIT.match(str(commit_sha)):
        raise PublicationIntegrityError("invalid commit SHA")
    return {"path": rel, "sha256": sha256_bytes(raw), "size": len(raw), "commit_sha": commit_sha}
def build_manifest(files, *, root=".", commit_sha=None, metadata=None):
    if commit_sha is not None and not _COMMIT.match(str(commit_sha)):
        raise PublicationIntegrityError("invalid commit SHA")
    entries = [make_entry(f, root=root, commit_sha=commit_sha) for f in files]
    paths = [e["path"] for e in entries]
    if len(paths) != len(set(paths)): raise PublicationIntegrityError("duplicate manifest path")
    return {"schema": SCHEMA, "version": 1, "commit_sha": commit_sha, "metadata": metadata or {},
            "files": sorted(entries, key=lambda e: e["path"])}
def verify_bytes(expected_sha256, actual):
    if not isinstance(expected_sha256, str) or not _SHA.match(expected_sha256):
        raise PublicationIntegrityError("invalid expected SHA-256")
    actual_sha = sha256_bytes(actual)
    if not hmac.compare_digest(actual_sha, expected_sha256):
        raise PublicationIntegrityError("publication byte mismatch")
    return True
def verify_manifest(manifest, *, root="."):
    if not isinstance(manifest, dict) or manifest.get("schema") != SCHEMA or manifest.get("version") != 1:
        raise PublicationIntegrityError("unsupported publication manifest")
    if manifest.get("commit_sha") is not None and not _COMMIT.match(str(manifest["commit_sha"])):
        raise PublicationIntegrityError("invalid manifest commit SHA")
    entries = manifest.get("files")
    if not isinstance(entries, list): raise PublicationIntegrityError("manifest files must be list")
    seen = set(); results = []
    for e in entries:
        if not isinstance(e, dict): raise PublicationIntegrityError("malformed manifest entry")
        try: rel = _relative(e.get("path"))
        except Exception as exc: results.append({"path": e.get("path"), "ok": False, "error": str(exc)}); continue
        if rel in seen: raise PublicationIntegrityError("duplicate manifest path")
        seen.add(rel)
        if e.get("commit_sha") is not None and manifest.get("commit_sha") is not None and e["commit_sha"] != manifest["commit_sha"]:
            raise PublicationIntegrityError("entry commit SHA disagrees with manifest")
        if not isinstance(e.get("size"), int) or e["size"] < 0: raise PublicationIntegrityError("invalid entry size")
        if not isinstance(e.get("sha256"), str) or not _SHA.match(e["sha256"]): raise PublicationIntegrityError("invalid entry sha256")
        try: raw = _read(root, rel)
        except PublicationIntegrityError as exc:
            results.append({"path": rel, "ok": False, "error": str(exc)}); continue
        ok = len(raw) == e["size"] and hmac.compare_digest(sha256_bytes(raw), e["sha256"])
        results.append({"path": rel, "ok": ok, "sha256": sha256_bytes(raw), "size": len(raw)})
    return {"ok": bool(results) and all(r["ok"] for r in results), "files": results}
def sign_manifest(manifest, key):
    if not isinstance(key, (bytes, bytearray)) or not key: raise PublicationIntegrityError("signing key required")
    body = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(bytes(key), body, hashlib.sha256).hexdigest()
def verify_manifest_signature(manifest, key, signature):
    expected = sign_manifest(manifest, key)
    if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
        raise PublicationIntegrityError("manifest signature mismatch")
    return True
def verify_remote_source(expected_sha256, remote_bytes, *, expected_size=None):
    if expected_size is not None:
        if not isinstance(expected_size, int) or expected_size < 0: raise PublicationIntegrityError("invalid expected size")
        if len(remote_bytes) != expected_size: raise PublicationIntegrityError("publication size mismatch")
    return verify_bytes(expected_sha256, remote_bytes)
