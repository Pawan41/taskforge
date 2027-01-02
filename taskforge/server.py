"""Small web page: start a run and watch each step. python -m taskforge.server"""
import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import pipeline

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
SAMPLES = ROOT / "samples"
REPO = Path(os.environ.get("TASKFORGE_REPO", ROOT / "click"))
TOKEN = os.environ.get("RUN_TOKEN", "")
busy = threading.Lock()
IDEA = "mark two command options as mutually exclusive, with a clear error if both are passed"


def start(run_id):
    try:
        pipeline.run(REPO, RUNS / run_id, IDEA)
    finally:
        busy.release()


def saved_run():
    """The newest finished and scored run kept in samples/."""
    for file in sorted(SAMPLES.glob("*/run.json"), reverse=True):
        try:
            run = json.loads(file.read_text())
        except ValueError:
            continue
        score = run.get("result", {}).get("score")
        if run.get("status") == "done" and isinstance(score, (int, float)):
            return dict(run, saved=file.parent.name)
    return None


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            page = (Path(__file__).parent / "index.html").read_bytes()
            return self.reply(200, page, "text/html; charset=utf-8")
        if self.path == "/saved":
            run = saved_run()
            return self.reply(200 if run else 404, run or {"error": "No saved run yet"})
        run_id = self.path.removeprefix("/runs/")
        file = RUNS / run_id / "run.json"
        if run_id.isalnum() and file.is_file():
            return self.reply(200, file.read_bytes())
        self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/run":
            return self.reply(404, {"error": "Not found"})
        if TOKEN and self.headers.get("X-Run-Token") != TOKEN:
            return self.reply(403, {"error": "Wrong access code"})
        if not busy.acquire(blocking=False):
            return self.reply(409, {"error": "A run is already in progress"})
        run_id = uuid.uuid4().hex[:8]
        threading.Thread(target=start, args=(run_id,), daemon=True).start()
        self.reply(200, {"id": run_id})


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    if host != "127.0.0.1" and not TOKEN:
        raise SystemExit("Set RUN_TOKEN before making the server public.")
    print(f"TaskForge on http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
