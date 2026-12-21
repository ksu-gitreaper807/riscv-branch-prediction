"""Replay the measured region of the two RV64I demo binaries."""
import json
import re
import subprocess
import sys
from pathlib import Path

chipyard = Path(sys.argv[1]).resolve()
nm = chipyard / ".conda-env/riscv-tools/bin/riscv64-unknown-elf-nm"
commit = re.compile(r"^C0:\s+(\d+) \[1\] pc=\[([0-9a-f]+)\].*? inst=\[([0-9a-f]+)\]")
report = {}
for mode in ("baseline", "branchless"):
    symbols = {}
    for line in subprocess.check_output([nm, mode + ".elf"], text=True).splitlines():
        address, kind, name = line.split()
        symbols[name] = int(address, 16)
    trace = Path(mode + ".trace").read_text()
    assert "*** PASSED ***" in trace
    rows = [(int(m[1]), int(m[2], 16), int(m[3], 16))
            for line in trace.splitlines() if (m := commit.match(line))]
    start = next(i for i, row in enumerate(rows) if row[1] == symbols["region_begin"])
    end = next(i for i in range(start, len(rows)) if rows[i][1] == symbols["region_end"])
    counters = [1] * 64
    events = []
    for i in range(start, end):
        cycle, pc, insn = rows[i]
        if insn & 0x7f != 0x63:
            continue
        imm = ((insn >> 31) << 12 | ((insn >> 7) & 1) << 11 |
               ((insn >> 25) & 63) << 5 | ((insn >> 8) & 15) << 1)
        target = pc + (imm - 8192 if imm >= 4096 else imm)
        next_pc = rows[i + 1][1]
        assert target != pc + 4 and next_pc in (pc + 4, target)
        taken = next_pc == target
        index = (pc >> 2) % len(counters)
        before = counters[index]
        predicted = before >= 2
        counters[index] = max(0, min(3, before + (1 if taken else -1)))
        label = "loop_branch" if pc == symbols["loop_branch"] else "parity_branch"
        assert pc == symbols[label]
        events.append(dict(cycle=cycle, pc=hex(pc), label=label, taken=taken,
                           predicted_taken=predicted, hit=predicted == taken,
                           state_before=before, state_after=counters[index]))
    for label, outcomes in (("loop_branch", [True]*7 + [False]),
                            ("parity_branch", [True, False]*4 if mode == "baseline" else [])):
        assert [e["taken"] for e in events if e["label"] == label] == outcomes
    misses = sum(not e["hit"] for e in events)
    assert misses == (10 if mode == "baseline" else 2)
    report[mode] = dict(loop_instructions=end-start, loop_cycles=rows[end][0]-rows[start][0],
                        conditional_branches=len(events), replay_misses=misses,
                        simulation_wall_seconds=float(Path(mode + ".seconds").read_text()),
                        events=events)
    print(mode, {k: v for k, v in report[mode].items() if k != "events"})
Path("branch-replay.json").write_text(json.dumps(report, indent=2) + "\n")
