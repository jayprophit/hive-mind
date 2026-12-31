"""Bounded distributed computing mesh model (stdlib only).

Implements worker identity/authorization, capability discovery, self-reported
vs measured telemetry (HM-F011), leases, checkpoints, duplicate suppression
(HM-F008) and quota/energy summaries. This is an in-process contract + simulator;
no claim of physical GPU/accelerator execution or measured multi-host fabric.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import sqlite3
import time

from . import crypto

DOMAINS = [
    "cpu", "gpu", "npu", "tpu", "fpga", "asic", "vm", "container", "wasm",
    "browser_worker", "edge", "mobile", "cloud", "volunteer", "low_bit",
    "quantum_simulation", "quantum_hardware", "storage_mesh",
]


class WorkerRegistry:
    def __init__(self, state_db: str | None = None, strict_crypto: bool = False,
                 require_enrollment_proof: bool = False):
        self.workers: dict = {}
        self._tokens: dict = {}
        self._challenges: dict = {}
        self._public_keys: dict = {}
        self._revoked: set = set()
        self._enrollment_challenges: dict = {}
        self.fence_counter: int = 0
        self.strict_crypto = bool(strict_crypto)
        self.require_enrollment_proof = bool(require_enrollment_proof or strict_crypto)
        self.state_db = str(state_db) if state_db else None
        if self.state_db:
            con = sqlite3.connect(self.state_db, timeout=30)
            try:
                con.execute("CREATE TABLE IF NOT EXISTS identities(worker_id TEXT PRIMARY KEY, public_key TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)")
                con.execute("CREATE TABLE IF NOT EXISTS challenges(nonce TEXT PRIMARY KEY, worker_id TEXT NOT NULL, expires_at REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0)")
                con.commit()
            finally:
                con.close()

    def issue_enrollment_challenge(self, worker_id: str, ttl_seconds: float = 60.0) -> dict:
        """Single-use proof-of-private-key-possession challenge for enrolment (HM-AUTH-F001)."""
        import secrets
        nonce = secrets.token_hex(16)
        self._enrollment_challenges[nonce] = {"worker_id": str(worker_id), "expires_at": time.time() + float(ttl_seconds), "used": False}
        return {"ok": True, "worker_id": str(worker_id), "nonce": nonce,
                "message": "hive-worker-enroll/v1:" + str(worker_id) + ":" + nonce}

    def _verify_enrollment(self, worker_id: str, public_key: str, signature: dict | None, nonce: str | None) -> dict:
        if not signature or not nonce:
            return {"ok": False, "error": "enrollment_proof_required"}
        rec = self._enrollment_challenges.get(str(nonce))
        if not rec:
            return {"ok": False, "error": "unknown_enrollment_nonce"}
        if rec["used"]:
            return {"ok": False, "error": "replayed_enrollment_nonce"}
        if rec["worker_id"] != str(worker_id):
            return {"ok": False, "error": "enrollment_worker_mismatch"}
        if rec["expires_at"] < time.time():
            return {"ok": False, "error": "expired_enrollment_nonce"}
        message = "hive-worker-enroll/v1:" + str(worker_id) + ":" + str(nonce)
        if not crypto.verify(public_key, message, signature):
            return {"ok": False, "error": "invalid_enrollment_signature"}
        rec["used"] = True
        return {"ok": True}

    def register(self, worker_id: str, token: str, capabilities, *, domains=None,
                 resources: dict | None = None, authorization_scope: str = "local",
                 physical_hardware: bool = False, public_key: str | None = None,
                 enrollment_nonce: str | None = None, enrollment_signature: dict | None = None) -> dict:
        wid = str(worker_id)
        if self.strict_crypto and not public_key:
            raise ValueError("strict_crypto requires a public_key (legacy token identity rejected)")
        if public_key and self.require_enrollment_proof:
            proof = self._verify_enrollment(wid, public_key, enrollment_signature, enrollment_nonce)
            if not proof.get("ok"):
                raise ValueError("enrollment proof failed: " + str(proof.get("error")))
        if not wid or not token or not capabilities:
            raise ValueError("worker_id, token and capabilities required")
        self._tokens[wid] = hashlib.sha256(str(token).encode()).hexdigest()
        rec = {
            "worker_id": wid, "capabilities": sorted(set(capabilities)),
            "declared_capabilities": sorted(set(capabilities)),
            "verified_capabilities": [], "capabilities_verified": False,
            "public_key": public_key, "crypto_identity": bool(public_key), "identity_revoked": False,
            "domains": sorted(set(domains or ["cpu"])),
            "resources": copy.deepcopy(resources or {}),
            "telemetry": {"self_reported": {}, "measured": None, "telemetry_verified": False,
                          "last_seq": 0, "self_report_unverified": True},
            "authorization_scope": authorization_scope, "authorized": True,
            "physical_hardware": bool(physical_hardware),
            "state": "healthy", "registered_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.workers[wid] = rec
        if public_key:
            self._public_keys[wid] = public_key
            if self.state_db:
                con = sqlite3.connect(self.state_db, timeout=30)
                try:
                    con.execute("INSERT OR REPLACE INTO identities(worker_id, public_key, revoked) VALUES(?,?,0)", (wid, public_key))
                    con.commit()
                finally:
                    con.close()
        return copy.deepcopy(rec)

    def issue_challenge(self, worker_id: str, ttl_seconds: float = 60.0) -> dict:
        """Issue a single-use, expiring challenge for asymmetric worker proof (HM-F030)."""
        import secrets
        if worker_id in self._revoked:
            return {"ok": False, "error": "identity_revoked"}
        public_key = self._public_keys.get(worker_id)
        if self.state_db:
            con = sqlite3.connect(self.state_db, timeout=30)
            try:
                row = con.execute("SELECT public_key, revoked FROM identities WHERE worker_id=?", (worker_id,)).fetchone()
                if not row or row[1]:
                    return {"ok": False, "error": "identity_revoked" if row else "unknown_worker"}
                public_key = row[0]
            finally:
                con.close()
        if worker_id not in self.workers and not self.state_db:
            return {"ok": False, "error": "unknown_worker"}
        if not public_key:
            return {"ok": False, "error": "no_crypto_identity"}
        nonce = secrets.token_hex(16)
        expires = time.time() + float(ttl_seconds)
        if self.state_db:
            con = sqlite3.connect(self.state_db, timeout=30)
            try:
                con.execute("INSERT INTO challenges(nonce, worker_id, expires_at, used) VALUES(?,?,?,0)", (nonce, worker_id, expires))
                con.commit()
            finally:
                con.close()
        else:
            self._challenges[nonce] = {"worker_id": worker_id, "expires_at": expires, "used": False}
        return {"ok": True, "worker_id": worker_id, "nonce": nonce, "algorithm": "P-256-SHA256",
                "challenge": "hive-worker-challenge/v1:" + nonce}

    def verify_challenge(self, worker_id: str, nonce: str, signature: dict) -> dict:
        if self.state_db:
            con = sqlite3.connect(self.state_db, timeout=30)
            try:
                con.execute("BEGIN IMMEDIATE")
                rec = con.execute("SELECT worker_id, expires_at, used FROM challenges WHERE nonce=?", (nonce,)).fetchone()
                ident = con.execute("SELECT public_key, revoked FROM identities WHERE worker_id=?", (worker_id,)).fetchone()
                if not rec:
                    con.execute("ROLLBACK"); return {"ok": False, "error": "unknown_nonce"}
                if rec[2]:
                    con.execute("ROLLBACK"); return {"ok": False, "error": "replayed_nonce"}
                if rec[0] != worker_id:
                    con.execute("ROLLBACK"); return {"ok": False, "error": "worker_mismatch"}
                if float(rec[1]) < time.time():
                    con.execute("ROLLBACK"); return {"ok": False, "error": "expired_nonce"}
                if not ident or ident[1]:
                    con.execute("ROLLBACK"); return {"ok": False, "error": "identity_revoked"}
                public_key = ident[0]
                valid = crypto.verify(public_key, "hive-worker-challenge/v1:" + nonce, signature)
                if not valid:
                    con.execute("ROLLBACK"); return {"ok": False, "error": "invalid_proof"}
                con.execute("UPDATE challenges SET used=1 WHERE nonce=?", (nonce,))
                con.execute("COMMIT")
                return {"ok": True, "worker_id": worker_id, "proof_verified": True, "persistent": True,
                        "evidence": "ecdsa-p256:" + nonce[:8]}
            finally:
                con.close()
        rec = self._challenges.get(nonce)
        if not rec:
            return {"ok": False, "error": "unknown_nonce"}
        if rec["used"]:
            return {"ok": False, "error": "replayed_nonce"}
        if rec["worker_id"] != worker_id:
            return {"ok": False, "error": "worker_mismatch"}
        if rec["expires_at"] < time.time():
            return {"ok": False, "error": "expired_nonce"}
        if worker_id in self._revoked:
            return {"ok": False, "error": "identity_revoked"}
        public_key = self._public_keys.get(worker_id)
        if not public_key:
            return {"ok": False, "error": "no_crypto_identity"}
        valid = crypto.verify(public_key, "hive-worker-challenge/v1:" + nonce, signature)
        if not valid:
            return {"ok": False, "error": "invalid_proof"}
        rec["used"] = True
        return {"ok": True, "worker_id": worker_id, "proof_verified": True,
                "evidence": "ecdsa-p256:" + nonce[:8]}

    def revoke_identity(self, worker_id: str) -> dict:
        self._revoked.add(worker_id)
        if worker_id in self.workers:
            self.workers[worker_id]["identity_revoked"] = True
            self.workers[worker_id]["authorized"] = False
        if self.state_db:
            con = sqlite3.connect(self.state_db, timeout=30)
            try:
                con.execute("UPDATE identities SET revoked=1 WHERE worker_id=?", (worker_id,))
                con.commit()
            finally:
                con.close()
        return {"ok": True, "worker_id": worker_id, "revoked": True}

    def authenticate(self, worker_id: str, token: str | None) -> bool:
        # Crypto identities must never silently fall back to legacy token auth.
        if worker_id in self.workers and self.workers[worker_id].get("crypto_identity"):
            return False
        if worker_id not in self.workers and self.state_db:
            con = sqlite3.connect(self.state_db, timeout=30)
            try:
                row = con.execute("SELECT revoked FROM identities WHERE worker_id=?", (worker_id,)).fetchone()
                if row is not None:
                    return False  # known crypto identity: require signed challenge
            finally:
                con.close()
        import hmac
        exp = self._tokens.get(str(worker_id))
        if not exp or not token:
            return False
        return hmac.compare_digest(exp, hashlib.sha256(str(token).encode()).hexdigest())

    def authenticate_signed(self, worker_id: str, nonce: str, signature: dict) -> dict:
        return self.verify_challenge(worker_id, nonce, signature)

    def verify_capabilities(self, worker_id: str, verified_capabilities, evidence: str) -> dict:
        """Capabilities are untrusted self-declarations until independently verified (HM-F015)."""
        if worker_id not in self.workers:
            return {"ok": False, "error": "unknown_worker"}
        w = self.workers[worker_id]
        declared = set(w["declared_capabilities"])
        verified = sorted(set(verified_capabilities) & declared)
        w["verified_capabilities"] = verified
        w["capabilities"] = verified
        w["capabilities_verified"] = True
        w["capability_verification_evidence"] = str(evidence or "")
        return {"ok": True, "verified_capabilities": verified, "evidence": w["capability_verification_evidence"]}

    def report_telemetry(self, worker_id: str, token: str, self_reported: dict,
                         seq: int | None = None, timestamp: float | None = None,
                         max_age_seconds: float = 300.0) -> dict:
        if not self.authenticate(worker_id, token):
            return {"ok": False, "error": "unauthenticated_worker"}
        w = self.workers[worker_id]
        now = time.time()
        if timestamp is not None and (now - float(timestamp)) > float(max_age_seconds):
            return {"ok": False, "error": "stale_telemetry", "age_seconds": round(now - float(timestamp), 2)}
        if timestamp is not None and float(timestamp) > now + 30:
            return {"ok": False, "error": "future_timestamp"}
        last_seq = int(w["telemetry"].get("last_seq", 0))
        if seq is not None:
            if int(seq) <= last_seq:
                return {"ok": False, "error": "replayed_or_out_of_order_telemetry", "last_seq": last_seq}
            w["telemetry"]["last_seq"] = int(seq)
        else:
            w["telemetry"]["last_seq"] = last_seq + 1
        w["telemetry"]["self_reported"] = dict(self_reported)
        w["telemetry"]["telemetry_verified"] = False
        w["telemetry"]["self_report_unverified"] = True
        w["telemetry"]["reported_at"] = now
        return {"ok": True, "telemetry": copy.deepcopy(w["telemetry"])}

    def reconcile_telemetry(self, worker_id: str, measured: dict, tolerance: float = 0.25) -> dict:
        w = self.workers[worker_id]
        self_rep = w["telemetry"].get("self_reported", {})
        mismatches = []
        for k, v in measured.items():
            if k in self_rep and isinstance(v, (int, float)) and isinstance(self_rep[k], (int, float)):
                base = max(abs(float(v)), 1e-9)
                if abs(float(self_rep[k]) - float(v)) / base > tolerance:
                    mismatches.append({"metric": k, "self_reported": self_rep[k], "measured": v})
        w["telemetry"]["measured"] = dict(measured)
        w["telemetry"]["telemetry_verified"] = True
        w["telemetry"]["mismatches"] = mismatches
        w["telemetry"]["accuracy_flagged"] = bool(mismatches)
        return {"ok": True, "mismatches": mismatches, "telemetry_verified": True}

    def discover(self, capability: str = "", domain: str = "", only_verified_telemetry: bool = False,
                 require_verified_capabilities: bool = False) -> list:
        out = []
        for w in self.workers.values():
            if not w.get("authorized") or w.get("state") != "healthy":
                continue
            if require_verified_capabilities and not w.get("capabilities_verified"):
                continue
            if capability and capability not in w["capabilities"]:
                continue
            if domain and domain not in w["domains"]:
                continue
            if only_verified_telemetry and not w["telemetry"]["telemetry_verified"]:
                continue
            out.append(copy.deepcopy(w))
        return sorted(out, key=lambda x: x["worker_id"])


class MeshScheduler:
    """Lease + checkpoint + idempotency ledger; state can be exported/restored."""

    def __init__(self, registry: WorkerRegistry, default_lease_seconds: int = 30, secret: str = "hive-mesh-integrity"):
        self.registry = registry
        self.default_lease = default_lease_seconds
        self.secret = str(secret)
        self.leases: dict = {}
        self.ledger: dict = {}
        self.checkpoints: dict = {}
        self.fence_counter: int = 0

    def _checkpoint_digest(self, task_id: str, worker_id: str, state: dict) -> str:
        import json
        blob = json.dumps({"task": str(task_id), "worker": str(worker_id), "state": state},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256((self.secret + "|" + blob).encode()).hexdigest()

    def dispatch(self, task_id: str, capability: str, worker_id: str, token: str,
                 units: float = 1.0, quota: dict | None = None, _auth_verified: bool = False) -> dict:
        tid = str(task_id)
        if tid in self.ledger and self.ledger[tid]["status"] in ("completed", "in_progress"):
            return {"ok": False, "error": "duplicate_task_suppressed", "task_id": tid,
                    "status": self.ledger[tid]["status"], "result": self.ledger[tid].get("result")}
        if not _auth_verified and not self.registry.authenticate(worker_id, token):
            return {"ok": False, "error": "unauthenticated_worker"}
        w = self.registry.workers.get(worker_id)
        if not w or capability not in w["capabilities"]:
            return {"ok": False, "error": "capability_unavailable"}
        if quota is not None:
            used = sum(float(l.get("units", 0)) for l in self.leases.values()
                       if l.get("worker_id") == worker_id and l.get("state") == "active")
            active = sum(1 for l in self.leases.values()
                         if l.get("worker_id") == worker_id and l.get("state") == "active")
            if used + units > float(quota.get("max_units", float("inf"))) or active >= int(quota.get("max_tasks", 10**9)):
                return {"ok": False, "error": "quota_exceeded"}
        lease_id = "lease-" + hashlib.sha256(("%s:%s:%s:%s" % (tid, worker_id, time.time(), len(self.leases))).encode()).hexdigest()[:12]
        self.leases[lease_id] = {"lease_id": lease_id, "task_id": tid, "worker_id": worker_id,
                                 "capability": capability, "units": float(units), "state": "active",
                                 "expires_at": time.time() + self.default_lease}
        self.ledger[tid] = {"task_id": tid, "worker_id": worker_id, "status": "in_progress", "result": None}
        return {"ok": True, "lease_id": lease_id, "task_id": tid, "worker_id": worker_id}

    def checkpoint(self, task_id: str, worker_id: str, token: str, state: dict) -> dict:
        if not self.registry.authenticate(worker_id, token):
            return {"ok": False, "error": "unauthenticated_worker"}
        digest = self._checkpoint_digest(task_id, worker_id, state)
        self.checkpoints[str(task_id)] = {"state": copy.deepcopy(state),
                                          "worker_id": worker_id, "digest": digest,
                                          "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        return {"ok": True, "task_id": str(task_id), "digest": digest}

    def verify_checkpoint(self, task_id: str, checkpoint_record: dict | None = None) -> dict:
        rec = checkpoint_record if checkpoint_record is not None else self.checkpoints.get(str(task_id))
        if not rec:
            return {"valid": False, "error": "missing_checkpoint"}
        expected = self._checkpoint_digest(task_id, rec.get("worker_id"), rec.get("state"))
        valid = hmac.compare_digest(expected, rec.get("digest", ""))
        return {"valid": valid, "task_id": str(task_id), "worker_id": rec.get("worker_id"),
                "tampered": not valid}

    def dispatch_signed(self, task_id: str, capability: str, worker_id: str, nonce: str,
                        signature: dict, units: float = 1.0, quota: dict | None = None) -> dict:
        """Dispatch requiring asymmetric worker proof; no legacy token fallback (HM-F030)."""
        proof = self.registry.authenticate_signed(worker_id, nonce, signature)
        if not proof.get("ok"):
            return {"ok": False, "error": "signed_auth_failed", "detail": proof.get("error")}
        return self.dispatch(task_id, capability, worker_id, "", units=units, quota=quota, _auth_verified=True)

    def complete(self, task_id: str, worker_id: str, token: str, result, _auth_verified: bool = False) -> dict:
        tid = str(task_id)
        if not _auth_verified and not self.registry.authenticate(worker_id, token):
            return {"ok": False, "error": "unauthenticated_worker"}
        rec = self.ledger.get(tid)
        if rec and rec["status"] == "completed":
            return {"ok": True, "duplicate_suppressed": True, "result": rec.get("result"),
                    "executions": rec.get("executions", 1)}
        if not rec or rec["worker_id"] != worker_id:
            return {"ok": False, "error": "no_matching_lease"}
        rec["status"] = "completed"
        rec["result"] = result
        rec["executions"] = rec.get("executions", 0) + 1
        for l in self.leases.values():
            if l["task_id"] == tid and l["state"] == "active":
                l["state"] = "completed"
        return {"ok": True, "duplicate_suppressed": False, "result": result, "executions": 1}

    def complete_signed(self, task_id: str, worker_id: str, nonce: str, signature: dict, result) -> dict:
        proof = self.registry.authenticate_signed(worker_id, nonce, signature)
        if not proof.get("ok"):
            return {"ok": False, "error": "signed_auth_failed", "detail": proof.get("error")}
        return self.complete(task_id, worker_id, "", result, _auth_verified=True)

    def reclaim_expired(self, task_id: str, new_worker_id: str, token: str,
                        units: float = 1.0, quota: dict | None = None) -> dict:
        """Atomic expired-lease reclaim with fence increment (HM-F029)."""
        tid = str(task_id)
        rec = self.ledger.get(tid)
        if not rec:
            return {"ok": False, "error": "unknown_task"}
        if rec["status"] == "completed":
            return {"ok": False, "error": "task_already_completed", "duplicate_suppressed": True,
                    "result": rec.get("result")}
        if not self.registry.authenticate(new_worker_id, token):
            return {"ok": False, "error": "unauthenticated_worker"}
        expired = [l for l in self.leases.values()
                   if l["task_id"] == tid and l["state"] == "active" and l["expires_at"] < time.time()]
        if not expired and rec["status"] != "requires_recovery":
            return {"ok": False, "error": "lease_not_expired"}
        if quota is not None:
            active = sum(1 for l in self.leases.values()
                         if l.get("worker_id") == new_worker_id and l.get("state") == "active")
            if active >= int(quota.get("max_tasks", 10**9)):
                return {"ok": False, "error": "quota_exceeded"}
        for l in expired:
            l["state"] = "expired"
        self.fence_counter += 1
        lease_id = "lease-reclaim-" + hashlib.sha256((tid + new_worker_id + str(self.fence_counter)).encode()).hexdigest()[:12]
        self.leases[lease_id] = {"lease_id": lease_id, "task_id": tid, "worker_id": new_worker_id,
                                 "capability": rec.get("capability", ""), "units": float(units),
                                 "state": "active", "fence": self.fence_counter,
                                 "expires_at": time.time() + self.default_lease}
        rec["worker_id"] = new_worker_id
        rec["status"] = "in_progress"
        rec["fence"] = self.fence_counter
        return {"ok": True, "lease_id": lease_id, "task_id": tid, "worker_id": new_worker_id,
                "fence": self.fence_counter, "checkpoint_preserved": tid in self.checkpoints,
                "duplicate_suppressed": False}

    def recover_expired(self, task_id: str) -> dict:
        tid = str(task_id)
        rec = self.ledger.get(tid)
        if not rec:
            return {"ok": False, "error": "unknown_task"}
        if rec["status"] == "completed":
            return {"ok": True, "status": "completed", "duplicate_suppressed": True,
                    "result": rec.get("result"), "recovery_required": False}
        expired = any(l["task_id"] == tid and l["state"] == "active" and l["expires_at"] < time.time()
                      for l in self.leases.values())
        if expired or rec["status"] == "in_progress":
            rec["status"] = "requires_recovery"
            cp = copy.deepcopy(self.checkpoints.get(tid))
            return {"ok": True, "status": "requires_recovery", "recovery_required": True,
                    "checkpoint": cp, "checkpoint_valid": self.verify_checkpoint(tid, cp)["valid"],
                    "duplicate_execution_guarded": True}
        return {"ok": True, "status": rec["status"], "recovery_required": False}

    def energy_summary(self, measured: bool = True) -> dict:
        """Compute from measured telemetry only; otherwise returns estimate unavailable."""
        total_w, workers = 0.0, 0
        for w in self.registry.workers.values():
            if not w["telemetry"]["telemetry_verified"]:
                continue
            m = w["telemetry"].get("measured") or {}
            if isinstance(m.get("power_w"), (int, float)):
                total_w += float(m["power_w"])
                workers += 1
        if not measured or workers == 0:
            return {"measured": False, "note": "no verified measured power telemetry; estimates suppressed (HM-F011)"}
        return {"measured": True, "measured_workers": workers, "combined_power_w": round(total_w, 3),
                "kwh_24h": round(total_w * 24 / 1000.0, 4)}


def mesh_status() -> dict:
    return {
        "schema": "hive.mesh/v1",
        "domains": DOMAINS,
        "implemented": ["worker_identity_auth", "capability_discovery", "telemetry_self_vs_measured",
                        "leases", "quota_check", "checkpoints", "duplicate_suppression",
                        "interruption_recovery", "energy_summary_measured_only"],
        "boundaries": [
            "in-process contract + simulator only; no physical accelerator execution claimed",
            "self-reported telemetry unverified until reconciled with measurement",
            "tasks execute locally or in authorized processes; no unauthorized device use",
            "simulated/virtual hardware is not equivalent to physical GPU/quantum hardware",
        ],
    }
