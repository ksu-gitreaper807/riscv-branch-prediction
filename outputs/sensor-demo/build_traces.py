"""Rebuild the included trials on the desktop RocketConfig simulator."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
from tools.capture import capture

ROOT = Path(__file__).resolve().parent
MODES = ["branching", "masked", "fixed"]
# Same multiset in alternate/grouped/mixed. Distinct values in training.
ALT = [0,128,12,141,35,156,48,169,67,180,83,199,101,224,127,254]
MIX_ORDER = [1,3,0,5,7,2,4,6,9,8,11,13,10,15,12,14]
BAD = ALT.copy()
BAD[7] = 255
PACKETS = {
    "training": [v for i in range(8) for v in (3+i,145+i)],
    "alternate": ALT,
    "grouped": sorted(ALT),
    "mixed": [ALT[i] for i in MIX_ORDER],
    "fault": BAD,
}

def expected(samples):
    return -1 if 255 in samples else sum(v for v in samples if v >= 128)

def build(chipyard, mode, name):
    samples = PACKETS[name]
    answer = expected(samples)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        src = folder / "sensor.S"
        shutil.copyfile(ROOT/"sensor.S",src)
        header = (f"#define MODE {MODES.index(mode)}\n#define EXPECTED {answer}\n"
                  + "#define SAMPLES " + ",".join(map(str,samples)) + "\n")
        (folder/"fixture.h").write_text(header)
        result = capture(chipyard,src,folder)
    result.update(kernel=mode, packet=name, samples=samples, checked_result=answer)
    (ROOT/"traces"/f"{name}-{mode}.json").write_text(json.dumps(result,indent=2)+"\n")

if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("chipyard",type=Path)
    args=parser.parse_args()
    assert Counter(ALT)==Counter(PACKETS["mixed"])==Counter(PACKETS["grouped"])
    build(args.chipyard.resolve(),"branching","training")
    for name in ("alternate","grouped","mixed","fault"):
        for mode in MODES:
            build(args.chipyard.resolve(),mode,name)
