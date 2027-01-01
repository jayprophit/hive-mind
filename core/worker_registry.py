"""Durable authenticated worker registry for bounded Hive Mind execution."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

STATUSES = ("registered", "active", "draining", "suspended", "revoked")


class WorkerError(ValueError):
    pass


def _fingerprint(token):
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


class WorkerRegistry:
    def __init__(self, path, admin_token=None):
        self.path = str(path)
        self.admin_token = admin_token
        self._workers = {}
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                self._workers = dict(data.get("workers", {}))
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            raise WorkerError("invalid worker registry: %s" % exc) from exc

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"schema": "hive.worker-registry/v1", "workers": self._workers},
                      fh, sort_keys=True, indent=2)
            fh.write("\n")
        os.replace(tmp, self.path)

    @staticmethod
    def _check_auth(token, expected):
        if not expected or not isinstance(token, str) or not hmac.compare_digest(token, expected):
            raise WorkerError("authorization denied")

    def require_admin(self, admin_token):
        if not self.admin_token:
            raise WorkerError("registration authority required")
        self._check_auth(admin_token, self.admin_token)

    def register(self, worker_id, name, capabilities, environment, token, admin_token,
                 now=None):
        self.require_admin(admin_token)
        if not isinstance(token, str) or len(token) < 16:
            raise WorkerError("worker token must be at least 16 characters")
        if not worker_id or worker_id in self._workers:
            raise WorkerError("invalid or duplicate worker id")
        if not isinstance(capabilities, (list, tuple)) or not capabilities:
            raise WorkerError("capabilities required")
        if not isinstance(environment, dict) or not environment.get("os"):
            raise WorkerError("environment inventory required")
        now = time.time() if now is None else float(now)
        self._workers[worker_id] = {
            "worker_id": str(worker_id), "name": str(name), "capabilities": list(capabilities),
            "environment": dict(environment), "auth_fingerprint": _fingerprint(token),
            "status": "registered", "registered_at": now, "heartbeat_at": now,
            "authenticated": True,
        }
        self._save()
        return self.public(worker_id)

    def heartbeat(self, worker_id, token, *, capabilities=None, environment=None, now=None):
        w = self._workers.get(worker_id)
        if not w:
            raise WorkerError("unknown worker")
        if not hmac.compare_digest(_fingerprint(token), w.get("auth_fingerprint", "")):
            raise WorkerError("authorization denied")
        if w.get("status") in ("revoked", "suspended"):
            raise WorkerError("worker not active")
        w["status"] = "active"
        w["heartbeat_at"] = time.time() if now is None else float(now)
        if capabilities is not None:
            w["capabilities"] = list(capabilities)
        if environment is not None:
            w["environment"] = dict(environment)
        self._save()
        return self.public(worker_id)

    def set_status(self, worker_id, status, admin_token):
        self.require_admin(admin_token)
        if status not in STATUSES:
            raise WorkerError("invalid worker status")
        if worker_id not in self._workers:
            raise WorkerError("unknown worker")
        self._workers[worker_id]["status"] = status
        if status != "active":
            self._workers[worker_id]["authenticated"] = status != "revoked"
        self._save()
        return self.public(worker_id)

    def public(self, worker_id):
        w = self._workers.get(worker_id)
        if not w:
            raise WorkerError("unknown worker")
        return {k: v for k, v in w.items() if k != "auth_fingerprint"}

    def list_public(self):
        return [self.public(k) for k in sorted(self._workers)]

    def available(self):
        return [self.public(k) for k in sorted(self._workers)
                if self._workers[k].get("status") == "active"
                and self._workers[k].get("authenticated") is True]
