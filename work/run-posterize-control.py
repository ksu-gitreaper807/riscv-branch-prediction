"""Rebuild and time two four-shade preview kernels on Chipyard RocketConfig."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import random
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from host.capture import capture

ROOT = Path.cwd() / "outputs" / "posterize-demo"
WIDTH, HEIGHT = 36, 48


def replay_counts(events):
    counters = [1] * 64
    misses = 0
    for event in events:
        slot = (int(event["pc"], 16) >> 2) % 64
        value = counters[slot]
        taken = event["taken"]
        misses += (value >= 2) != taken
        counters[slot] = min(3, value + 1) if taken else max(0, value - 1)
    return misses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chipyard", type=Path)
    args = parser.parse_args()
    photo = (ROOT / "board-gray.bin").read_bytes()
    assert len(photo) == WIDTH * HEIGHT
    center = (HEIGHT // 2) * WIDTH + (WIDTH - 12) // 2
    chipyard = args.chipyard.resolve()

    def measure(job):
        case, pixels, mode = job
        name = f"{case}-{mode}"
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            samples = work / "input.bin"
            oracle = work / "expected.bin"
            samples.write_bytes(pixels)
            oracle.write_bytes(bytes(sum(x >= t for t in (64, 128, 192)) for x in pixels))
            (work / "fixture.h").write_text(
                f"#define SHIFT {int(mode == 'shift')}\n#define NSAMPLES {len(pixels)}\n"
                f"#define PIXELS {json.dumps(str(samples))}\n#define ORACLE {json.dumps(str(oracle))}\n")
            source = work / "posterize.S"
            shutil.copyfile(ROOT / source.name, source)
            trace = capture(chipyard, source, work)
        events = trace["events"]
        row = dict(pixels=len(pixels), branches=len(events), model_misses=replay_counts(events),
                   first_cycles=trace["loop_cycles"], repeat_cycles=trace["warm_cycles"],
                   instructions=trace["retired_instructions"])
        print(name, row, flush=True)
        if case == "strip":
            trace.update(case=case, kernel=mode, input_values=list(pixels))
            (ROOT / "results" / f"{name}.json").write_text(json.dumps(trace, indent=2) + "\n")
        return name, row

    cases = (("strip", photo[center:center+12]), ("levels", bytes(range(256))), ("photo", photo))
    jobs = [(case, pixels, mode) for case, pixels in cases for mode in ("threshold", "shift")]
    shuffled = list(range(256))
    random.Random(42).shuffle(shuffled)
    jobs.append(("shuffled-levels", bytes(shuffled), "threshold"))
    with ThreadPoolExecutor(max_workers=2) as workers:
        summary = dict(workers.map(measure, jobs[-1:]))
    (Path.cwd() / "work" / "posterize-control.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
