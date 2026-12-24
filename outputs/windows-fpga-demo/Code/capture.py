"""Test both compiled RV64I functions and record their branch events."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


PACKET = [128, 141, 0, 156, 169, 12, 35, 48, 180, 67, 199, 224, 83, 254, 101, 127]
FUNCTION = "sum_sensor_packet"
TEST_CASES = 1 + 256 + 16 * 256 + 4096


def output(argv):
    return subprocess.check_output(argv, text=True, encoding="utf-8")


def read_instructions(llvm, elf):
    disassembly = output([llvm / "llvm-objdump", "-d", "--disassemble-symbols=" + FUNCTION, elf])
    instructions = {}
    for line in disassembly.splitlines():
        match = re.match(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} ){3}[0-9a-f]{2})\s+(\S.*)$", line)
        if match:
            pc, word, assembly = match.groups()
            instructions[int(pc, 16)] = (int.from_bytes(bytes.fromhex(word), "little"), assembly.expandtabs(4))
    if not instructions:
        raise ValueError(f"No instructions found for {FUNCTION} in {elf}")
    return instructions


def split_calls(rows, instructions):
    calls = []
    call = []
    for pc in rows:
        if pc in instructions:
            call.append(pc)
        elif call:
            calls.append((call, pc))
            call = []
    if call or len(calls) != 2 or calls[0][0] != calls[1][0]:
        raise ValueError("The two fixture calls must execute the same complete function path")
    return calls[0]


def collect_events(pcs, caller_pc, instructions):
    events = []
    for pc, successor in zip(pcs, pcs[1:] + [caller_pc], strict=True):
        word, _ = instructions[pc]
        opcode = word & 0x7F
        if opcode == 0x63:
            offset = ((word >> 31) << 12 | ((word >> 7) & 1) << 11 |
                      ((word >> 25) & 63) << 5 | ((word >> 8) & 15) << 1)
            target = pc + offset - (8192 if offset & 4096 else 0)
            if target == pc + 4 or successor not in (target, pc + 4):
                raise ValueError(f"Unexpected next PC for branch at {pc:#x}: {successor:#x}")
            kind = "branch"
        elif opcode == 0x6F:
            offset = ((word >> 31) << 20 | ((word >> 12) & 255) << 12 |
                      ((word >> 20) & 1) << 11 | ((word >> 21) & 1023) << 1)
            target = pc + offset - (2097152 if offset & 1048576 else 0)
            if (word >> 7) & 31 or successor != target:
                raise ValueError(f"Unexpected direct transfer at {pc:#x}")
            kind = "jump"
        elif opcode == 0x67:
            if word != 0x00008067 or pc != pcs[-1]:
                raise ValueError(f"Unexpected indirect transfer at {pc:#x}")
            continue  # The call and return cross the isolated replay boundary.
        else:
            if successor != pc + 4:
                raise ValueError(f"Unexpected instruction path at {pc:#x}")
            continue
        events.append(dict(pc=hex(pc), kind=kind, length=4, taken=successor == target,
                           target=hex(target), next_pc=hex(successor)))
    return events


def reference_misses(events):
    history = 0
    table = [False] * 512
    misses = 0
    for event in events:
        if event["kind"] != "branch":
            continue
        pc = int(event["pc"], 16)
        index = ((pc >> 2) & 511) ^ ((pc >> 11) & 3) ^ ((((221 * history) & 255) >> 5) << 6)
        taken = event["taken"]
        misses += table[index] != taken
        table[index] = taken
        history = (history >> 1) | (int(taken) << 7)
    return misses


def capture(folder, phase, qemu, llvm):
    elf = folder / f"{phase}-fixture.elf"
    tested_elf = folder / f"{phase}-test_fixture.elf"
    source = folder / f"{phase}.c"
    log = folder / f"{phase}-execution.log"
    subprocess.run([qemu, tested_elf], check=True, timeout=20)
    subprocess.run([qemu, "-singlestep", "-d", "exec,nochain", "-D", log, elf],
                   check=True, timeout=20)
    instructions = read_instructions(llvm, elf)
    rows = [int(pc, 16) for pc in re.findall(
        r"^Trace \d+:\s+0x[0-9a-f]+\s+\[[0-9a-f]+/([0-9a-f]+)/", log.read_text(), re.M
    )]
    if not rows:
        raise ValueError(f"No single-instruction execution records in {log}")
    pcs, caller = split_calls(rows, instructions)
    events = collect_events(pcs, caller, instructions)
    branch_sites = sorted({int(event["pc"], 16) for event in events})
    locations = output([llvm / "llvm-addr2line", "-e", elf, *map(hex, branch_sites)]).splitlines()
    lines_by_pc = {}
    source_lines = source.read_text().splitlines()
    for pc, location in zip(branch_sites, locations, strict=True):
        line_number = int(location.rsplit(":", 1)[1])
        origin = "DWARF"
        # Clang omits the location on the original fault branch. The loaded
        # sample in a4 is compared against the 255 constant held in a3.
        if (line_number == 0 and phase == "before" and
                re.match(r"beq\s+a4, a3,", instructions[pc][1])):
            line_number, = (i for i, text in enumerate(source_lines, 1) if "if (x == 255)" in text)
            origin = "disassembly"
        if not 1 <= line_number <= len(source_lines):
            raise ValueError(f"Missing C line for {pc:#x}: {location}")
        lines_by_pc[pc] = line_number, origin
    for event in events:
        event["c_line_number"], event["source_mapping"] = lines_by_pc[int(event["pc"], 16)]
    assembly = "\n".join([FUNCTION + ":"] + [
        f"    {pc:08x}: {asm}" for pc, (_, asm) in instructions.items()
    ]) + "\n"
    (folder / f"{phase}-compiled.S").write_text(assembly)
    trace = {
        "program_passed": True,
        "trace_engine": output([qemu, "--version"]).splitlines()[0],
        "trace_method": "One executed guest instruction per translation block. Branch direction from the next executed guest PC.",
        "fixture": PACKET,
        "checked_result": 1451,
        "correctness_cases_passed": TEST_CASES,
        "compiler": output(["clang", "--version"]).splitlines()[0],
        "compiler_flags": "--target=riscv64-linux-gnu -march=rv64i -mabi=lp64 -O2 -fno-unroll-loops -fno-builtin",
        "source_file": source.name,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "elf_file": elf.name,
        "elf_sha256": hashlib.sha256(elf.read_bytes()).hexdigest(),
        "instruction_count": len(pcs),
        "function_bytes": len(instructions) * 4,
        "conditional_branches": sum(event["kind"] == "branch" for event in events),
        "direct_jumps": sum(event["kind"] == "jump" for event in events),
        "expected_direction_misses": reference_misses(events),
        "cycles": None,
        "events": events,
    }
    (folder / f"sensor-{phase}-trace.json").write_text(json.dumps(trace, indent=2) + "\n")
    print(f"{phase}: {TEST_CASES:,} RV64I checks passed; sum 1451; {len(pcs)} instructions; "
          f"{trace['conditional_branches']} conditional branches; {trace['function_bytes']} bytes; "
          f"{trace['expected_direction_misses']} modeled direction misses")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qemu", type=Path, required=True)
    parser.add_argument("--llvm", type=Path, default=Path("/usr/lib/llvm-18/bin"))
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    for phase in ("before", "after"):
        capture(folder, phase, args.qemu.resolve(), args.llvm.resolve())
