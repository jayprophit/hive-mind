"""Durable authenticated worker registry with stale-heartbeat and concurrency safety."""
from __future__ import annotations
import contextlib, copy, hashlib, hmac, json, os, time
try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX
    fcntl = None

STATUSES = ("registered", "active", "draining", "suspended", "revoked")
DEFAULT_HEARTBEAT_TTL = 120.0


class WorkerError(ValueError):
    pass


def _fingerprint(token):
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def _schema_worker(wid, w):
    if not isinstance(wid, str) or not wid or not isinstance(w, dict):
        raise WorkerError("invalid worker record")
    for key in ("name", "auth_fingerprint", "status", "registered_at", "heartbeat_at"):
        if key not in w:
            raise WorkerError("worker missing %s" % key)
    if w["status"] not in STATUSES:
        raise WorkerError("invalid worker status")
    caps = w.get("capabilities")
    if not isinstance(caps, list) or not caps or not all(isinstance(c, str) and c.strip() for c in caps):
        raise WorkerError("invalid capabilities")
    env = w.get("environment")
    if not isinstance(env, dict) or not isinstance(env.get("os"), str) or not env["os"].strip():
        raise WorkerError("invalid environment inventory")
    if not isinstance(w["auth_fingerprint"], str) or len(w["auth_fingerprint"]) != 64:
        raise WorkerError("invalid credential fingerprint")
    for key in ("registered_at", "heartbeat_at"):
        if isinstance(w[key], bool) or not isinstance(w[key], (int, float)):
            raise WorkerError("invalid timestamp")
    if not isinstance(w.get("authenticated"), bool):
        raise WorkerError("invalid authentication state")


class WorkerRegistry:
    def __init__(self, path, admin_token=None):
        self.path = str(path)
        self.admin_token = admin_token
        self._workers = {}
        self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
        except FileNotFoundError:
            self._workers = {}
            return
        except (OSError, ValueError) as exc:
            raise WorkerError("invalid worker registry: %s" % exc) from exc
        if not isinstance(data, dict) or data.get("schema") != "hive.worker-registry/v1" or not isinstance(data.get("workers"), dict):
            raise WorkerError("invalid worker registry schema")
        for wid, worker in data["workers"].items():
            _schema_worker(wid, worker)
        self._workers = data["workers"]

    @contextlib.contextmanager
    def _locked(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        lock_path = self.path + ".lock"
        with open(lock_path, "a+", encoding="utf-8") as lock:
            if fcntl is not None:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                self._load()
                yield
            finally:
                if fcntl is not None:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _save(self):
        tmp = self.path + ".tmp.%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"schema": "hive.worker-registry/v1", "workers": self._workers},
                      fh, sort_keys=True, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)

    @staticmethod
    def _check_auth(token, expected):
        if not expected or not isinstance(token, str) or not hmac.compare_digest(token, expected):
            raise WorkerError("authorization denied")

    def require_admin(self, admin_token):
        if not self.admin_token:
            raise WorkerError("registration authority required")
        self._check_auth(admin_token, self.admin_token)

    @staticmethod
    def _validate_updates(capabilities, environment):
        if capabilities is not None:
            if not isinstance(capabilities, (list, tuple)) or not capabilities or not all(
                    isinstance(c, str) and c.strip() for c in capabilities):
                raise WorkerError("capabilities must be non-empty strings")
        if environment is not None:
            if not isinstance(environment, dict) or not isinstance(environment.get("os"), str) or not environment["os"].strip():
                raise WorkerError("environment inventory must include os")

    def register(self, worker_id, name, capabilities, environment, token, admin_token, now=None):
        self.require_admin(admin_token)
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise WorkerError("invalid worker id")
        if not isinstance(name, str) or not name.strip():
            raise WorkerError("invalid worker name")
        self._validate_updates(capabilities, environment)
        if not isinstance(token, str) or len(token) < 16:
            raise WorkerError("worker token must be at least 16 characters")
        now = time.time() if now is None else float(now)
        with self._locked():
            if worker_id in self._workers:
                raise WorkerError("duplicate worker id")
            self._workers[worker_id] = {
                "worker_id": worker_id, "name": name.strip(), "capabilities": list(capabilities),
                "environment": copy.deepcopy(environment), "auth_fingerprint": _fingerprint(token),
                "status": "registered", "registered_at": now, "heartbeat_at": now,
                "authenticated": True, "revoked_at": None,
            }
            self._save()
        return self.public(worker_id)

    def heartbeat(self, worker_id, token, *, capabilities=None, environment=None, now=None):
        self._validate_updates(capabilities, environment)
        with self._locked():
            w = self._workers.get(worker_id)
            if not w:
                raise WorkerError("unknown worker")
            if not isinstance(token, str) or not hmac.compare_digest(_fingerprint(token), w["auth_fingerprint"]):
                raise WorkerError("authorization denied")
            if w["status"] in ("revoked", "suspended"):
                raise WorkerError("worker not active")
            now_value = time.time() if now is None else float(now)
            if now_value < w["heartbeat_at"] - 5:
                raise WorkerError("heartbeat timestamp regression")
            w["status"] = "active"
            w["heartbeat_at"] = now_value
            if capabilities is not None:
                w["capabilities"] = list(capabilities)
            if environment is not None:
                w["environment"] = copy.deepcopy(environment)
            self._save()
        return self.public(worker_id)

    def set_status(self, worker_id, status, admin_token, now=None):
        self.require_admin(admin_token)
        if status not in STATUSES:
            raise WorkerError("invalid worker status")
        with self._locked():
            if worker_id not in self._workers:
                raise WorkerError("unknown worker")
            w = self._workers[worker_id]
            w["status"] = status
            w["authenticated"] = status != "revoked"
            if status == "revoked":
                w["revoked_at"] = time.time() if now is None else float(now)
            self._save()
        return self.public(worker_id)

    def public(self, worker_id):
        w = self._workers.get(worker_id)
        if not w:
            raise WorkerError("unknown worker")
        return copy.deepcopy({k: v for k, v in w.items() if k != "auth_fingerprint"})

    def list_public(self):
        return [self.public(k) for k in sorted(self._workers)]

    def available(self, now=None, ttl_seconds=DEFAULT_HEARTBEAT_TTL, required_capabilities=()):
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, (int, float)) or ttl_seconds < 0:
            raise WorkerError("invalid heartbeat ttl")
        now_value = time.time() if now is None else float(now)
        needed = set(required_capabilities or ())
        result = []
        for wid in sorted(self._workers):
            w = self._workers[wid]
            if w.get("status") != "active" or w.get("authenticated") is not True:
                continue
            age = now_value - float(w["heartbeat_at"])
            if age < -5 or age > float(ttl_seconds):
                continue
            if not needed.issubset(set(w.get("capabilities", []))):
                continue
            result.append(self.public(wid))
        return result
