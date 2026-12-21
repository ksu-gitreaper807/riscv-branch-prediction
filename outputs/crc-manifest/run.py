"""Build and time both manifest verifiers on the desktop Rocket simulator."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

demo = Path(__file__).resolve().parent
sys.path.insert(0, str(demo.parent / "sensor-demo/tools"))
from capture import capture

sys.path.insert(0, str(demo.parent / "edge-rocket-lcd"))
sys.path.insert(0, str(demo.parent / "edge-rocket-lcd/tests"))
from replay import encode
from check import check_report

chipyard = Path(sys.argv[1]).expanduser().resolve()
for name in ("original", "edited"):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        compiler = chipyard / ".conda-env/riscv-tools/bin/riscv64-unknown-elf-gcc"
        subprocess.run([compiler, "-O2", "-march=rv64i", "-mabi=lp64", "-mcmodel=medany",
                        "-msmall-data-limit=0", "-ffreestanding", "-fno-optimize-crc", "-fno-if-conversion",
                        "-fno-if-conversion2", "-S", demo / (name + ".c"),
                        "-o", work / "kernel.s"], check=True)
        wrapper = work / "benchmark.S"
        wrapper.write_bytes((demo / "benchmark.S").read_bytes())
        trace = capture(chipyard, wrapper, work)

    history = 0
    table = [False] * 512
    misses = 0
    for event in trace["events"]:
        _, fetch = encode(event)
        index = ((fetch >> 2) & 511) ^ ((fetch >> 11) & 3) ^ ((((221 * history) & 255) >> 5) << 6)
        prediction = table[index]
        event.update(fetch_pc=hex(fetch), history_before=history, table_index=index,
                     predicted_taken=prediction, direction_hit=prediction == event["taken"])
        misses += int(not event["direction_hit"])
        table[index] = event["taken"]
        history = (history >> 1) | (int(event["taken"]) << 7)
    check_report(trace)
    trace.update(version=name, predictor="Cold serialized EDGE Rocket direction model",
                 direction_misses=misses, branches=len(trace["events"]))
    (demo / (name + "-report.json")).write_text(json.dumps(trace, indent=2) + "\n")
    print(name, {k: trace[k] for k in ("branches","direction_misses","loop_cycles","warm_cycles")})
