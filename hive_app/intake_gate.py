"""WP-RI-0006 local P0/P1 checklist. Never dispatches or accepts a package."""
import hashlib
import json
import sqlite3
from contextlib import closing

from .intake_plan import seed_plan


class IntakeGate:
    """The trusted host supplies the owner, policy and private audit path.

    Approval is an explicit authenticated decision for one review attempt.
    A successful checklist is only eligible for independent review.
    """

    def __init__(self, path, policy, owner):
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("configured owner required")
        self.path, self.policy, self.owner = path, policy, owner
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS intake_attempts (
                seq INTEGER PRIMARY KEY, recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
                package TEXT NOT NULL, priority TEXT NOT NULL, digest TEXT NOT NULL,
                result TEXT NOT NULL, reasons TEXT NOT NULL)""")

    def review(self, package_id, priority, *, owner_token=None, approved=False):
        """Check a canonical seed proposal, never a caller-supplied proposal body."""
        if not isinstance(package_id, str) or not isinstance(priority, str):
            raise ValueError("package ID and priority must be strings")
        package = next((p for p in seed_plan()["packages"]
                        if p["work_package_id"] == package_id), None)
        reasons = []
        digest = ""
        if package is None:
            reasons.append("unknown_or_held")
        else:
            digest = hashlib.sha256(json.dumps(
                package, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if priority not in ("P0", "P1"):
            reasons.append("unsupported_priority")
        if approved is not True:
            reasons.append("owner_approval_required")
        if self.policy.require_auth is not True:
            reasons.append("authentication_disabled")
        elif package and priority in ("P0", "P1"):
            capability = f"intake.review:{priority}:{package_id}"
            check = self.policy.check(self.owner, capability, auth_token=owner_token,
                                      approved=approved is True)
            if not check["allowed"]:
                reasons.extend(check["reasons"] or ["policy_denied"])

        result = "blocked" if reasons else "awaiting_independent_review"
        # Commit before returning. A storage error cannot produce a positive decision.
        with closing(sqlite3.connect(self.path)) as db, db:
            attempt = db.execute(
                "INSERT INTO intake_attempts(package, priority, digest, result, reasons) "
                "VALUES (?, ?, ?, ?, ?)",
                (package_id, priority, digest, result, json.dumps(reasons))).lastrowid
        return {"attempt": attempt, "work_package_id": package_id, "priority": priority,
                "proposal_sha256": digest, "result": result, "reasons": reasons,
                "accepted": False, "dispatch_enabled": False}

    def history(self, package_id):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT * FROM intake_attempts WHERE package=? ORDER BY seq",
                              (package_id,))
            return [dict(row, reasons=json.loads(row["reasons"])) for row in rows]
