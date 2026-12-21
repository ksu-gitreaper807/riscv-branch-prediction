"""Measure one real luma row on the desktop's Rocket RTL simulator."""
import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from capture import capture

HERE = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chipyard", type=Path)
    p.add_argument("row", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    row = args.row.read_bytes()
    if not row or len(row) % 4:
        raise ValueError("This four-wide benchmark requires a positive multiple of four pixels")
    args.out.mkdir(parents=True, exist_ok=True)
    results = {}
    for mode, name in enumerate(("scalar", "four_serial", "four_scheduled")):
        with TemporaryDirectory() as temp:
            work = Path(temp)
            src = work / "row.S"
            shutil.copyfile(HERE / "row.S", src)
            (work / "fixture.h").write_text(
                f'#define MODE {mode}\n#define WIDTH {len(row)}\n'
                f'#define EXPECTED {sum(x < 32 for x in row)}\n'
                f'#define ROW_PATH {json.dumps(str(args.row.resolve()))}\n')
            result = capture(args.chipyard.resolve(), src, work)
        result.update(pixels=len(row), dark_pixels=sum(x < 32 for x in row))
        (args.out / (name+".json")).write_text(json.dumps(result,indent=2)+"\n")
        counters = [1] * 64
        misses = 0
        for event in result["events"]:
            idx = (int(event["pc"],16)>>2) % len(counters)
            value = counters[idx]
            misses += int((value >= 2) != event["taken"])
            counters[idx] = max(0,min(3,value + (1 if event["taken"] else -1)))
        results[name] = dict(instructions=result["retired_instructions"],replay_misses=misses, first_cycles=result["loop_cycles"],repeat_cycles=result["warm_cycles"],
                             branches=len(result["events"]),dark_pixels=result["dark_pixels"])
    print(json.dumps(results,indent=2))
    (args.out/"row-summary.json").write_text(json.dumps(results,indent=2)+"\n")
if __name__=="__main__":
    main()
