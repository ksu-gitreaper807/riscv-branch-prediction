"""Compile a bare-metal RV64I demo and capture its measured region on Rocket."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

def capture(root, source, directory, *, include_jumps=False):
    tools = root / ".conda-env/riscv-tools/bin"
    elf = directory / "program.elf"
    subprocess.run([tools / "riscv64-unknown-elf-gcc", "-g", "-march=rv64i", "-mabi=lp64",
                    "-nostdlib", "-nostartfiles", "-static", "-Wl,--no-relax", "-T",
                    root / "toolchains/riscv-tools/riscv-tests/env/p/link.ld", source, "-o", elf], check=True)
    print("[ROCKET] Compiled. Running the program and checking its result.", flush=True)
    run = subprocess.run([root / "sims/verilator/simulator-chipyard.harness-RocketConfig",
                          "+permissive", "+loadmem="+str(elf), "+dramsim", "+dramsim_ini_dir="+str(root/"generators/testchipip/src/main/resources/dramsim2_ini"),
                          "+max-cycles=200000", "+verbose", "+permissive-off", elf],
                         cwd=directory, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=90)
    if run.returncode or "*** PASSED ***" not in run.stderr:
        raise RuntimeError("Rocket workload failed. " + run.stderr[-800:])
    symbols = {name: int(addr, 16) for addr, _, name in
               (line.split() for line in subprocess.check_output([tools/"riscv64-unknown-elf-nm", elf], text=True).splitlines())}
    rows = [(int(c), int(pc,16), int(ins,16)) for c,pc,ins in
            re.findall(r"^C0:\s+(\d+) \[1\] pc=\[([0-9a-f]+)\].*? inst=\[([0-9a-f]+)\]", run.stderr, re.M)]
    start = next(i for i,row in enumerate(rows) if row[1] == symbols["region_begin"])
    end = next(i for i in range(start,len(rows)) if rows[i][1] == symbols["region_end"])
    warm_start = next(i for i in range(end+1,len(rows)) if rows[i][1] == symbols["region_begin"])
    warm_end = next(i for i in range(warm_start,len(rows)) if rows[i][1] == symbols["region_end"])
    if [r[1:] for r in rows[start:end]] != [r[1:] for r in rows[warm_start:warm_end]]:
        raise ValueError("Repeated filter call executed a different instruction sequence")
    events = []
    for i in range(start,end):
        cycle, pc, word = rows[i]
        if include_jumps and word & 127 == 0x6f:
            if (word >> 7) & 31:
                raise ValueError("Unexpected call in pixel kernel")
            events.append(dict(pc=hex(pc), taken=True, kind="jump", length=4,
                               target=hex(rows[i+1][1]), cycle=cycle))
            continue
        if word & 127 != 0x63:
            continue
        offset = (word >> 31 << 12) | ((word >> 7 & 1) << 11) | ((word >> 25 & 63) << 5) | ((word >> 8 & 15) << 1)
        target = pc + (offset-8192 if offset >= 4096 else offset)
        successor = rows[i+1][1]
        if target == pc+4 or successor not in (target,pc+4):
            raise ValueError(f"Ambiguous branch at {pc:#x}")
        event = dict(pc=hex(pc), taken=successor==target, cycle=cycle)
        if include_jumps:
            event.update(kind="branch", length=4, target=hex(target))
        events.append(event)
    locations = {}
    for pc in dict.fromkeys(e["pc"] for e in events):
        loc = subprocess.check_output([tools/"riscv64-unknown-elf-addr2line","-e",elf,pc],text=True).strip()
        locations[pc] = Path(loc).name
    for e in events:
        e["source"] = locations[e["pc"]]
    return dict(source_file=source.name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),program_passed=True,
                retired_instructions=end-start, loop_cycles=rows[end][0]-rows[start][0],warm_cycles=rows[warm_end][0]-rows[warm_start][0],events=events)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("chipyard",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    with TemporaryDirectory() as d:
        result=capture(a.chipyard.resolve(),a.source.resolve(),Path(d))
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(f"[TRACE READY] {len(result['events'])} conditional branches; {a.out}")
