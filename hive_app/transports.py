"""In-process transport compatible with iOS sandbox (no local TCP sockets).

Provides an explicit alternative to HTTP sockets for local coordination and
tests. It is not a claim of native iOS HTTP serving; remote HTTP remains for
desktop/hosted environments.
"""
from __future__ import annotations

import copy


class InProcessBus:
    def __init__(self):
        self._handlers: dict = {}

    def register(self, endpoint: str, handler) -> None:
        self._handlers[str(endpoint)] = handler

    def get(self, endpoint: str, path: str, timeout: float | None = None):
        return self._call(endpoint, "GET", path, None)

    def post(self, endpoint: str, path: str, body: dict, timeout: float | None = None):
        return self._call(endpoint, "POST", path, body)

    def _call(self, endpoint: str, method: str, path: str, body):
        fn = self._handlers.get(str(endpoint))
        if fn is None:
            raise ConnectionError("endpoint_not_registered:" + str(endpoint))
        return copy.deepcopy(fn({"method": method, "path": str(path), "body": copy.deepcopy(body)}))


def transport_status() -> dict:
    return {
        "schema": "hive.transports/v1",
        "modes": {
            "in_process_bus": {"available": True, "requires_sockets": False,
                               "use": "iOS/local in-process coordination and tests"},
            "http_loopback": {"available": "platform-dependent", "requires_sockets": True,
                              "use": "desktop/hosted Hive node and Agent-Bridge HTTP APIs"},
            "remote_service": {"available": "authorized environments only", "requires_sockets": True,
                               "use": "federation/remote execution via authorised services"},
        },
        "ios_note": "iOS sandbox cannot bind loopback TCP sockets in this runtime; use in-process bus or remote service. Native iOS HTTP serving is not claimed.",
    }
