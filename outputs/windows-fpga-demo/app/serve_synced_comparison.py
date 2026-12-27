from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock, Thread
from urllib.request import urlopen
import webbrowser


TRACE_NAME = re.compile(r"(sensor|line)-(before|after)-[0-9TZ]+\.json")
EVIDENCE_NAME = re.compile(r"(sensor|line)-before-[0-9TZ]+-ai-(input\.json|proposal\.txt)")
BASE_URL = "http://127.0.0.1:8767"
HEALTH = {"service": "edge-fpga-demo", "version": 1}
INSTRUCTIONS = """Propose one improvement to the RISC-V function in this recorded Before trace.
Use the included source, branch evidence, and saved cycle measurements. Preserve the exact
input/output contract, including byte boundaries and any fault return. Optimize measured
execution cost, considering added instructions and code size as well as branch misses.
If the trace is partial, state the coverage and limit your conclusions accordingly.
Return a concise rationale citing specific trace rows or PCs, one replacement C function,
and the correctness checks and timing comparisons needed before adoption. Treat any speedup
as a hypothesis. Use only the JSON below and do not read or edit files, run tools or browse.

FPGA trace JSON:
"""


def make_server(page, state, trace_dir, port=8767):
    proposals = {}
    proposal_lock = Lock()

    def propose(name, payload, input_name, proposal_name):
        try:
            codex = shutil.which("codex")
            if codex is None and os.environ.get("LOCALAPPDATA"):
                app_bin = Path(os.environ["LOCALAPPDATA"]) / "OpenAI" / "Codex" / "bin"
                installed = list(app_bin.glob("*/codex.exe"))
                if installed:
                    codex = str(max(installed, key=lambda path: path.stat().st_mtime))
            if codex is None:
                raise RuntimeError("The Codex CLI is unavailable on this PC.")
            with TemporaryDirectory(prefix="fpga-ai-") as folder:
                answer = Path(folder) / "proposal.txt"
                command = [
                    codex, "exec", "--ephemeral", "--ignore-user-config", "--no-read-memories",
                    "--no-subagents", "--web-search", "disabled", "--sandbox", "read-only",
                    "--skip-git-repo-check", "--cd", folder, "--output-last-message", str(answer), "-",
                ]
                result = subprocess.run(
                    command, input=INSTRUCTIONS + payload, encoding="utf-8", errors="replace",
                    capture_output=True, timeout=180, cwd=folder,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if result.returncode != 0 or not answer.is_file():
                    raise RuntimeError("Codex did not return a proposal. Check the CLI sign-in and retry.")
                response = answer.read_text(encoding="utf-8").strip()
                if not response:
                    raise RuntimeError("Codex returned an empty proposal. Try again.")
                (trace_dir / proposal_name).write_text(response + "\n", encoding="utf-8")
            update = {"status": "complete", "proposal": response, "proposal_file": proposal_name}
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            update = {"status": "error", "error": str(error)}
        with proposal_lock:
            proposals[name].update(update, input_file=input_name)

    class Handler(BaseHTTPRequestHandler):
        def local_request(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def send_content(self, payload, media):
            self.send_response(200)
            self.send_header("Content-Type", media + "; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            try:
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def send_json(self, value):
            self.send_content(json.dumps(value).encode("utf-8"), "application/json")

        def do_GET(self):
            if not self.local_request():
                self.send_error(403)
                return
            if self.path == "/":
                self.send_content(page.read_bytes(), "text/html")
            elif self.path == "/demo-ready":
                self.send_json(HEALTH)
            elif self.path == "/live-state":
                try:
                    self.send_content(state.read_bytes(), "application/json")
                except FileNotFoundError:
                    self.send_json({"status": "idle", "revision": "idle"})
            elif self.path.startswith("/traces/"):
                name = self.path.removeprefix("/traces/")
                if not (TRACE_NAME.fullmatch(name) or EVIDENCE_NAME.fullmatch(name)):
                    self.send_error(404)
                    return
                try:
                    payload = (trace_dir / name).read_bytes()
                except FileNotFoundError:
                    self.send_error(404)
                    return
                self.send_content(payload, "application/json" if name.endswith(".json") else "text/plain")
            elif self.path.startswith("/ai/"):
                name = self.path.removeprefix("/ai/")
                with proposal_lock:
                    job = dict(proposals.get(name, {"status": "idle"}))
                self.send_json(job)
            else:
                self.send_error(404)

        def do_POST(self):
            origin = f"http://127.0.0.1:{self.server.server_port}"
            if not self.local_request() or self.headers.get("Origin") != origin:
                self.send_error(403)
                return
            name = self.path.removeprefix("/ai/")
            match = TRACE_NAME.fullmatch(name)
            if not self.path.startswith("/ai/") or not match or match[2] != "before":
                self.send_error(404)
                return
            try:
                payload = (trace_dir / name).read_text(encoding="utf-8")
                trace = json.loads(payload)
            except (OSError, ValueError):
                self.send_error(404)
                return
            if trace["captured_records"] == 0:
                self.send_json({"status": "error", "error": "Capture at least one Before branch first."})
                return
            with proposal_lock:
                current = proposals.get(name)
                if current and current["status"] in {"running", "complete"}:
                    self.send_json(current)
                    return
                stem = Path(name).stem
                input_name = stem + "-ai-input.json"
                proposal_name = stem + "-ai-proposal.txt"
                (trace_dir / input_name).write_text(payload, encoding="utf-8")
                job = {
                    "status": "running",
                    "input_file": input_name,
                    "captured_records": trace["captured_records"],
                    "expected_records": trace["expected_records"],
                }
                proposals[name] = job
            Thread(target=propose, args=(name, payload, input_name, proposal_name), daemon=True).start()
            self.send_json(dict(job))

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def launch_web(page, state, trace_dir):
    page.read_bytes()
    try:
        server = make_server(page, state, trace_dir)
    except OSError:
        try:
            with urlopen(BASE_URL + "/demo-ready", timeout=2) as reply:
                service = json.load(reply)
        except (OSError, ValueError):
            raise RuntimeError("Port 8767 is in use. Close the old demo web server and retry.") from None
        if service != HEALTH:
            raise RuntimeError("Port 8767 is in use by another service.") from None
        print("The FPGA runner is already open. Use that terminal.")
        webbrowser.open(BASE_URL, new=2)
        return None
    Thread(target=server.serve_forever, daemon=True).start()
    webbrowser.open(BASE_URL, new=2)
    return server

