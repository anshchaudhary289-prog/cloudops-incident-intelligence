"""CloudOps Incident Intelligence - Day 1 starter.

Zero dependencies: runs on plain Python 3.10+ (no pip install needed).
Run:  python app.py     then open http://localhost:8000
"""
import json
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA = Path(__file__).with_name("data.json")
DEFAULT = {"endpoints": [{"name": "Example", "url": "https://example.com"}], "history": []}


def load():
    if DATA.exists():
        try:
            return json.loads(DATA.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return json.loads(json.dumps(DEFAULT))


def save(state):
    DATA.write_text(json.dumps(state, indent=2), encoding="utf-8")


def check(url):
    start = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CloudOpsMonitor/0.1"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            code = resp.status
        return {"up": code < 400, "status_code": code,
                "latency_ms": round((time.time() - start) * 1000), "error": None}
    except urllib.error.HTTPError as e:
        return {"up": False, "status_code": e.code,
                "latency_ms": round((time.time() - start) * 1000), "error": str(e)}
    except Exception as e:  # DNS, timeout, refused, TLS...
        return {"up": False, "status_code": None,
                "latency_ms": round((time.time() - start) * 1000), "error": str(e)}


PAGE = """<!doctype html><html><head><meta charset="utf-8">
<title>CloudOps Incident Intelligence</title>
<style>body{font-family:system-ui;margin:2rem;background:#0f172a;color:#e2e8f0}
.card{background:#1e293b;border-radius:12px;padding:1rem 1.25rem;margin:.75rem 0}
.up{color:#4ade80}.down{color:#f87171}input,button{padding:.5rem;border-radius:8px;border:0}
button{background:#f97316;color:#fff;cursor:pointer}</style></head><body>
<h1>CloudOps Incident Intelligence</h1>
<p>Endpoint uptime, checked live. Downtime alerts arrive in plain language (SNS, Day 2).</p>
<form id="add"><input name="name" placeholder="Name" required>
<input name="url" placeholder="https://your-site.com" required size="34">
<button>Add endpoint</button></form>
<div id="list">Loading...</div>
<script>
async function refresh(){
  const s = await (await fetch('/api/status')).json();
  document.getElementById('list').innerHTML = s.endpoints.map(e =>
    `<div class="card"><b>${e.name}</b> — ${e.url}<br>
     <span class="${e.last && e.last.up ? 'up':'down'}">
     ${e.last ? (e.last.up ? 'UP' : 'DOWN') : 'not checked yet'}</span>
     ${e.last ? `· HTTP ${e.last.status_code ?? '-'} · ${e.last.latency_ms} ms · ${e.last.checked_at}` : ''}
     ${e.last && e.last.error ? `<br><small>${e.last.error}</small>` : ''}</div>`).join('');
}
document.getElementById('add').onsubmit = async ev => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  await fetch('/api/endpoints', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({name:f.get('name'), url:f.get('url')})});
  ev.target.reset(); refresh();
};
refresh(); setInterval(refresh, 30000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, body, ctype="application/json", code=200):
        raw = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/":
            return self._send(PAGE, "text/html; charset=utf-8")
        if self.path == "/api/status":
            state = load()
            for ep in state["endpoints"]:
                result = check(ep["url"])
                result["checked_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                ep["last"] = result
                state["history"].append({"name": ep["name"], "url": ep["url"], **result})
            state["history"] = state["history"][-200:]
            save(state)
            return self._send(json.dumps(state))
        if self.path == "/health":
            return self._send(json.dumps({"ok": True}))
        self._send(json.dumps({"error": "not found"}), code=404)

    def do_POST(self):
        if self.path != "/api/endpoints":
            return self._send(json.dumps({"error": "not found"}), code=404)
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        name, url = str(payload.get("name", "")).strip(), str(payload.get("url", "")).strip()
        if not name or not url.startswith(("http://", "https://")):
            return self._send(json.dumps({"error": "name and http(s) url required"}), code=400)
        state = load()
        if not any(e["url"] == url for e in state["endpoints"]):
            state["endpoints"].append({"name": name, "url": url})
            save(state)
        self._send(json.dumps({"ok": True}), code=201)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Running at http://localhost:8000  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
