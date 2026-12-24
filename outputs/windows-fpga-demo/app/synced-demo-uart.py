import json
import logging
import sys
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

here = Path(__file__).parent
root = Path.cwd()
combined = root / "outputs/edge-combined"
if (here / "board" / "replay.py").is_file():
    combined = here / "board"
sys.path[:0] = [str(here / "live-python"), str(combined / "tests"), str(combined)]
import serial
from check import check_report
from demo_functions import FUNCTIONS
from demo_sites import BRANCH_SITES
from replay import LOG, PhysicalPhaseToggle, PhysicalReset, ResetAwarePort, replay

sensor = root / "outputs/sensor-demo/board-run-0d89Yu"
line = root / "outputs/line-count"
examples = {
    "1": ("sensor", "Sensor packet", (sensor / "before-trace.json", 48, 0, 18), (sensor / "after-trace.json", 16, 0, 0)),
    "2": ("line", "Line counter", (line / "original.json", 128, 0, 7), (line / "inverted.json", 128, 127, 1)),
}
if "--catalog" in sys.argv:
    from demo_catalog import load_catalog
    examples, _ = load_catalog(sys.argv[sys.argv.index("--catalog") + 1])
state_file = here / "live-demo-state.json"
state = {"status": "idle", "result": None, "pending": None, "traces": {}}
log_path = Path(sys.argv[2]).resolve()
trace_dir = log_path.parent / "fpga-traces"
log = log_path.open("a", encoding="utf-8", buffering=1)
LOG.setLevel(logging.INFO)

def note(message="", *, screen=True):
    if screen:
        print(message, flush=True)
    log.write(message + "\n")

def write_json(path, value):
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    try:
        temp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        for attempt in range(5):
            try:
                temp.replace(path)
                return
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.015)
    finally:
        temp.unlink(missing_ok=True)


def publish(**changes):
    state.update(changes, revision=uuid4().hex)
    write_json(state_file, state)


class DemoReplayPort(ResetAwarePort):
    def read(self, size, *, timeout=None):
        if timeout is None:
            timeout = 900 if size == 9 else 8
        self.deadline = time.monotonic() + timeout
        return super().read(size)

    def read_byte(self):
        while time.monotonic() < self.deadline:
            byte = super().read_byte()
            if byte:
                return byte
        return b""

    def wait_for_controls(self):
        while self.read(1, timeout=900):
            pass


class PredictorLog(logging.Handler):
    def __init__(self, events, sites, manual, example, name, phase, workload):
        super().__init__()
        self.events = events
        self.sites = sites
        self.manual = manual
        self.seq = 0
        self.trainers = {}
        trace_dir.mkdir(exist_ok=True)
        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y%m%dT%H%M%S%fZ")
        self.path = trace_dir / f"{example}-{phase}-{timestamp}.json"
        c, asm = FUNCTIONS[(example, phase)]
        self.capture = {
            "schema_version": 1,
            "example": example,
            "workload": name,
            "phase": phase,
            "started_at_utc": now.isoformat(),
            "status": "recording",
            "predictor": "RocketConfig ece7b9ad on EDGE Artix-7, cold serialized replay",
            "transport": {"port": sys.argv[1], "baud": 115200},
            "provenance": {
                "fpga_uart": "Prediction, lookup history, BHT index, BTB hit and predicted target",
                "input_trace": workload.get("trace_engine", "Chipyard RocketConfig simulator"),
                "derived": "Updated history, trained bit and previous training PC reconstructed from the recorded events",
            },
            "source": {"equivalent_c": c, "riscv_assembly": asm},
            "expected_records": len(events),
            "captured_records": 0,
            "direction_hits": 0,
            "direction_misses": 0,
            "events": [],
        }
        if "loop_cycles" in workload:
            self.capture["rocket_simulator_cycles"] = {
                "first_run": workload["loop_cycles"], "repeat": workload["warm_cycles"],
            }
        else:
            self.capture["compiled_execution"] = {
                key: workload[key] for key in ("checked_result", "instruction_count", "function_bytes",
                                               "correctness_cases_passed", "elf_sha256", "source_sha256")
            }
        write_json(self.path, self.capture)

    def finish(self, status, reason=None):
        self.capture["status"] = status
        if reason is not None:
            self.capture["stop_reason"] = reason
        write_json(self.path, self.capture)


    def emit(self, record):
        step = self.seq + 1
        total = len(self.events)
        if record.msg.startswith("[RESET"):
            note(record.getMessage())
        elif record.msg.startswith("[UPLOAD ACK"):
            if self.manual:
                note(f"[{step:03}/{total:03}] Branch ready. SW23 steps; SW4 high runs automatically.")
            publish(status="waiting", pending={"seq": step, "total": total})
    def result_received(self, row):
        self.seq = row["sequence"]
        step, total = self.seq, len(self.events)
        kind = row.get("kind", "branch")
        conditional = kind == "branch"
        pc, index = row["pc"], row["table_index"]
        history = row["history_before"]
        predicted, actual = ("T" if row[key] else "N" for key in ("predicted_taken", "taken"))
        verdict = "HIT" if row["direction_hit"] else "MISS"
        site, c_line, asm_line, explanation = self.sites[int(pc, 16)]
        source = {"site": site, "c_line": c_line, "assembly_line": asm_line, "meaning": explanation}
        if isinstance(c_line, int):
            source["c_line_number"] = c_line
            source["c_line"] = self.capture["source"]["equivalent_c"].splitlines()[c_line - 1].strip()
        if "source_mapping" in row:
            source["mapping"] = row["source_mapping"]
        previous_trainer = self.trainers.get(index) if conditional else None
        history_after = (history >> 1) | (int(row["taken"]) << 7) if conditional else history
        if conditional:
            self.trainers[index] = pc
        predicted_target, actual_target = row["predicted_target"], row.get("target")
        if not row["taken"]:
            target_result = "fall-through"
        elif predicted_target is None:
            target_result = "no prediction"
        elif actual_target is None:
            target_result = "unverified"
        else:
            target_result = "hit" if int(predicted_target, 16) == int(actual_target, 16) else "miss"
        self.capture["events"].append({
            "sequence": step,
            "pc": pc,
            "fetch_pc": row["fetch_pc"],
            "kind": kind.lower(),
            "source": source,
            "prediction": {
                "predicted_taken": row["predicted_taken"],
                "actual_taken": row["taken"],
                "direction_verdict": verdict.lower(),
                "predicted_target": predicted_target,
                "actual_target": actual_target,
                "executed_next_pc": row.get("next_pc"),
            },
            "heuristics": {
                "direction_source": "BHT" if conditional else "unconditional",
                "global_history_before": f"{history:08b}",
                "global_history_after": f"{history_after:08b}",
                "bht_lookup_index": f"0x{index:03X}",
                "direction_bit_before": int(row["predicted_taken"]) if conditional else None,
                "direction_bit_after": int(row["taken"]) if conditional else None,
                "previous_trainer_pc": previous_trainer,
                "btb_hit": row["btb_hit"],
                "target_check": target_result,
                "sw21_pages_viewed": [],
            },
        })
        self.capture["captured_records"] = step
        self.capture["direction_hits" if row["direction_hit"] else "direction_misses"] += 1
        write_json(self.path, self.capture)
        note(f"[{step:03}/{total:03}] {pc} {kind.upper():<6} "
             f"H={history:08b} I={index:03X} P={predicted} A={actual} {verdict}",
             screen=self.manual or step <= 8 or step > total - 2 or verdict == "MISS")
        publish(status="running", pending=None, page_event=None, result={
            "id": uuid4().hex, "seq": step, "total": total, "pc": pc, "kind": kind.upper(),
            "site": site, "explanation": explanation, "history": f"{history:08b}", "index": f"{index:03X}",
            "predicted": predicted, "actual": actual, "verdict": verdict,
            "history_after": f"{history_after:08b}", "previous_trainer": previous_trainer,
            "btb_hit": row["btb_hit"], "predicted_target": row["predicted_target"],
            "actual_target": row.get("target"),
        })

    def page_received(self, page):
        if result := state.get("result"):
            self.capture["events"][-1]["heuristics"]["sw21_pages_viewed"].append(page)
            write_json(self.path, self.capture)
            note(f"[SW21 PAGE] {page} at {result['pc']}")
            publish(page_event={"id": uuid4().hex, "page": page, "result": result["id"]})


def run_phase(port, selected, phase, manual):
    example, name, before, after = examples[selected]
    file, conditionals, jumps, expected_misses = before if phase == "before" else after
    saved = json.loads(file.read_text(encoding="utf-8"))
    workload = saved.get("workload", saved)
    events = [
        {field: event[field] for field in ("pc", "taken", "kind", "length", "fetch_pc", "target",
                                           "next_pc", "source_mapping") if field in event}
        for event in saved["events"]
    ]
    sites = BRANCH_SITES[(example, phase)]
    unknown = {event["pc"] for event in events if int(event["pc"], 16) not in sites}
    if unknown:
        raise ValueError(f"No displayed source line for {sorted(unknown)}")
    note(f"\n=== {name} / {phase.title()} / {len(events)} control transfers ===")
    handler = PredictorLog(events, sites, manual, example, name, phase, workload)
    note(f"[TRACE JSON] {handler.path}")
    state["traces"].setdefault(example, {})[phase] = handler.path.name
    publish(status="starting", example=example, phase=phase, result=None, pending=None, page_event=None)
    synced = DemoReplayPort(port, on_page=handler.page_received)
    LOG.addHandler(handler)
    try:
        report = replay(synced, {"events": events}, on_result=handler.result_received, phase_toggle=True)
        check_report(report)
        n = sum(e.get("kind", "branch") == "branch" for e in report["events"])
        misses = report["direction_misses"]
        if (n, report["records"] - n, misses) != (conditionals, jumps, expected_misses):
            raise ValueError("Hardware totals differ from the saved comparison")
    except (PhysicalPhaseToggle, PhysicalReset, KeyboardInterrupt) as error:
        handler.finish("interrupted", str(error) or "Stopped at the terminal")
        raise
    except (OSError, ValueError, AssertionError) as error:
        handler.finish("error", str(error))
        raise
    finally:
        LOG.removeHandler(handler)
    handler.finish("complete")
    note(f"[PASS] FPGA UART: {n} conditional branches, {jumps} direct jumps, {misses} direction misses")
    if "loop_cycles" in workload:
        note(f"       Rocket simulation: {workload['loop_cycles']} first-run cycles, {workload['warm_cycles']} repeat cycles")
    else:
        note(f"       Compiled RV64I execution: {workload['instruction_count']} function instructions, "
             f"{workload['function_bytes']} function bytes, checked sum {workload['checked_result']}")
    return synced


def run(selection, manual):
    if selection == "3":
        queue = deque((item, phase) for item in ("1", "2") for phase in ("before", "after"))
    else:
        queue = deque([(selection[0], "after" if selection.endswith("a") else "before")])
    with serial.Serial(sys.argv[1], 115200, timeout=0.25, write_timeout=5) as port:
        port.reset_input_buffer()
        while queue:
            selected, phase = queue.popleft()
            while True:
                try:
                    synced = run_phase(port, selected, phase, manual)
                    if not queue:
                        publish(status="complete", pending=None)
                        note("Trace complete. Open its JSON in the webpage. SW20 switches code; SW22 returns to the menu.")
                        synced.wait_for_controls()
                    break
                except PhysicalPhaseToggle:
                    phase = "after" if phase == "before" else "before"
                    if queue and queue[0] == (selected, phase):
                        queue.popleft()
                    note(f"[SW20 TOGGLE] {phase.title()} code. Restarting at the first branch.")

server = None
if "--launch-web" in sys.argv:
    from serve_synced_comparison import launch_web
    server = launch_web(log_path.parent / "fpga-four-panel-comparison.html", state_file, trace_dir)
    if server is None:
        log.close()
        sys.exit()
    publish(status="idle")

note(f"EDGE Artix-7 | physical FPGA UART | {sys.argv[1]} | 115200 8N1")
note("Synced code view: http://127.0.0.1:8767/  |  P = prediction, A = actual")
manual = "--manual" in sys.argv
selection = sys.argv[sys.argv.index("--example") + 1] if "--example" in sys.argv else ""
try:
    while True:
        try:
            if selection in {"1", "2", "3", "1b", "1a", "2b", "2a"}:
                note("SW5 low. With SW4 low, press SW23 when Branch ready appears. SW4 high runs automatically.")
                note("SW20 toggles Before / After. SW21 opens heuristics. SW22 returns to the menu.")
                run(selection, manual)
        except PhysicalReset:
            publish(status="reset", result=None, pending=None, page_event=None)
            if sys.stdout.isatty():
                print("\033[2J\033[H", end="", flush=True)
            note("[SW22 RESET] FPGA replay cancelled. Choose an example.")
        except KeyboardInterrupt:
            note("[STOPPED] Choose another example from the menu.")
            publish(status="stopped", pending=None)
        except (OSError, ValueError, TimeoutError, AssertionError) as error:
            note(f"[ERROR] {error}")
            publish(status="error", pending=None, error=str(error))
        try:
            note("\n1b / 1a: Sensor before / after    2b / 2a: Line counter before / after")
            mode = "manual" if manual else "automatic"
            prompt = f"[1] Sensor  [2] Line counter  [3] Both  [M] Mode ({mode})  [Q] Quit > "
            log.write(prompt + "\n")
            selection = input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if selection == "q":
            break
        if selection == "m":
            manual = not manual
            note("Set physical SW4 low." if manual else "Set physical SW4 high.")
finally:
    if server is not None:
        server.shutdown()
        server.server_close()
    note(f"UART log: {log.name}")
    log.close()

