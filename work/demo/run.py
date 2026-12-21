"""Build both workloads and run the installed Rocket RTL simulator."""
import argparse
import subprocess
from pathlib import Path
from time import perf_counter

parser = argparse.ArgumentParser()
parser.add_argument("chipyard", type=Path)
args = parser.parse_args()
root = args.chipyard.resolve()
bin_dir = root / ".conda-env/riscv-tools/bin"
source = Path(__file__).resolve().with_name("loop.S")
sim = root / "sims/verilator/simulator-chipyard.harness-RocketConfig"
for mode in ("baseline", "branchless"):
    elf = mode + ".elf"
    defines = ["-DBRANCHLESS"] if mode == "branchless" else []
    subprocess.run([
        bin_dir / "riscv64-unknown-elf-gcc", "-march=rv64i", "-mabi=lp64",
        "-g", "-nostdlib", "-nostartfiles", "-static", "-Wl,--no-relax",
        "-T", root / "toolchains/riscv-tools/riscv-tests/env/p/link.ld",
        *defines, source, "-o", elf,
    ], check=True)
    with open(mode + ".stdout", "w") as stdout, open(mode + ".trace", "w") as trace:
        start = perf_counter()
        subprocess.run([
            sim, "+permissive", "+dramsim",
            f"+dramsim_ini_dir={root}/generators/testchipip/src/main/resources/dramsim2_ini",
            "+max-cycles=200000", "+verbose", "+permissive-off", elf,
        ], check=True, stdin=subprocess.DEVNULL, stdout=stdout, stderr=trace, timeout=60)
        seconds = perf_counter() - start
    Path(mode + ".seconds").write_text(f"{seconds:.6f}\n")
    print(f"{mode}: {seconds:.3f} s")
