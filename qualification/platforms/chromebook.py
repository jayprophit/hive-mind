"""Run inside Chromebook Linux, then open the printed localhost URL in ChromeOS Chrome."""
import sys
from pathlib import Path
from http.server import ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hive_app.server import HiveHandler

PAGE = b"""<!doctype html><title>Hive Mind device check</title>
<h1 id="result">Waiting for the dashboard</h1>
<iframe id="dashboard" src="/" style="width:96vw;height:75vh"></iframe>
<script>
const out = document.querySelector('#result');
let remaining = 60;
const timer = setInterval(() => {
  const doc = document.querySelector('#dashboard').contentDocument;
  if (doc?.querySelector('#health')?.textContent.startsWith('ok') &&
      doc.querySelector('#research-proposals li')) {
    clearInterval(timer);
    out.textContent = /CrOS /.test(navigator.userAgent)
      ? "PASS - ChromeOS browser reported, health and proposals rendered"
      : "Dashboard passed, ChromeOS unconfirmed";
  } else if (--remaining === 0) {
    clearInterval(timer);
    out.textContent = "FAIL - dashboard timeout";
  }
}, 500);
</script>"""


class DeviceCheck(HiveHandler):
    def do_GET(self):
        if self.path != "/device-check":
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8787), DeviceCheck) as server:
        print("Open http://localhost:8787/device-check in the host browser", flush=True)
        server.serve_forever()
