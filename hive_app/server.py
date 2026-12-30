"""HTTP server for the Hive Mind full-stack app (stdlib HTTP + SQLite)."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import service


class HiveHandler(BaseHTTPRequestHandler):
    server_version = "HiveMind/4.0"
    db_path = None
    report_path = None
    static_dir = None

    def _send(self, head_only: bool = False) -> None:
        status, ctype, body, headers = service.dispatch(
            self.command, self.path, self.db_path, self.report_path, self.static_dir
        )
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        self._send()

    def do_HEAD(self) -> None:  # noqa: N802
        self._send(head_only=True)

    def do_POST(self) -> None:  # noqa: N802
        self._send()

    def do_PUT(self) -> None:  # noqa: N802
        self._send()

    def log_message(self, fmt: str, *args) -> None:  # quieter logs
        return


def make_server(host: str = "127.0.0.1", port: int = 8787, db_path=None,
                report_path=None, static_dir=None) -> ThreadingHTTPServer:
    handler = type(
        "BoundHiveHandler",
        (HiveHandler,),
        {"db_path": db_path, "report_path": report_path, "static_dir": static_dir},
    )
    return ThreadingHTTPServer((host, int(port)), handler)


def serve(host: str = "127.0.0.1", port: int = 8787, db_path=None) -> None:
    httpd = make_server(host, port, db_path)
    addr = "%s:%d" % httpd.server_address[:2]
    print("Hive Mind full-stack app: http://%s" % addr)
    print("Endpoints: /api/health /api/stack /api/knowledge/stats /api/knowledge/search?q=... /api/federation /api/benchmark")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
