"""Validate the checked-in demo without opening a serial port or launching Vivado."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import urlopen

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base / "app"))
from demo_catalog import load_catalog
from demo_sites import BRANCH_SITES
from serve_synced_comparison import HEALTH, make_server

bit = base / "FPGA" / "edge_combined_three_pages.bit"
assert hashlib.sha256(bit.read_bytes()).hexdigest() == "2d7ed79b2614849dedb32300969f05b514eaee5412487b27e0936f647e40e92f", bit
assert bit.name in (bit.parent / "program.tcl").read_text()
for key, (example, name, before, after) in load_catalog(base / "data/catalog.json")[0].items():
    summary = json.loads((base / "fpga-traces" / (name + ".json")).read_text(encoding="utf8"))["summary"]
    for phase, (path, n, jumps, misses) in zip(("before", "after"), (before, after)):
        trace = json.loads(path.read_text(encoding="utf8"))
        workload = trace.get("workload", trace)
        assert workload["program_passed"] and len(trace["events"]) == n + jumps, path
        assert summary["fpga_direction_misses"][phase] == misses, path
        assert summary["rocket_first_run_cycles"][phase] == workload["loop_cycles"], path
        assert summary["rocket_repeat_run_cycles"][phase] == workload["warm_cycles"], path
        assert all(int(event["pc"], 16) in BRANCH_SITES[example, phase] for event in trace["events"]), path
        print(name, phase, n + jumps, "events,", misses, "expected misses")

with TemporaryDirectory() as tmp:
    state = Path(tmp) / "state.json"
    state.write_text('{"status":"idle"}')
    page = base / "fpga-four-panel-comparison.html"
    with make_server(page, state, base / "fpga-traces", port=0) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            def get(route):
                with urlopen(f"http://127.0.0.1:{server.server_port}/{route}", timeout=5) as response:
                    return response.read()
            assert json.loads(get("demo-ready")) == HEALTH
            assert json.loads(get("live-state"))["status"] == "idle"
            assert get("") == page.read_bytes()
        finally:
            server.shutdown()
print("PASS bitstream, trace metadata, source mappings and local web server")
