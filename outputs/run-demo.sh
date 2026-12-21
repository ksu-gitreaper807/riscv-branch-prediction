#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/Desktop/chipyard/.conda-env/bin:$PATH"
if [ "$#" -eq 0 ]; then
    read -rp 'Select 1 for unchanged Rocket trace replay or 2 for VexRiscv input fuzzing: ' mode
else
    mode=$1
fi
case "$mode" in
    1|trace)
        build=$(mktemp -d)
        trap 'rm -rf "$build"' EXIT
        bash ffmpeg-blackframe/ai_loop/build-sim.sh "$build" > "$build/build.log" 2>&1 || {
            tail -30 "$build/build.log"
            exit 1
        }
        python3 - "$build/obj/Vedge_rocket" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, 'edge-rocket-lcd/tests')
from check import Pins, replay, check_report
folder = Path('ffmpeg-blackframe/ai_loop/review-demo/ai-run/1x-backedge')
trace = json.loads((folder/'trace.json').read_text())
pins = Pins(sys.argv[1])
try:
    report = replay(pins, trace)
    check_report(report)
finally:
    pins.proc.stdin.close()
    pins.proc.wait(timeout=15)
original = json.loads((folder/'report.json').read_text())
assert report['events'] == original['events'], 'Replayed events differ from saved report'
print('Rocket original trace:',report['records'],'events,',report['direction_misses'],'misses. All events matched.')
print('Report:',(folder/'report.json').resolve())
PY
        ;;
    2|fuzz)
        bash edge-fuzzer/dry-run.sh
        echo "Report: $PWD/edge-fuzzer/results.json"
        ;;
    *) echo 'Use trace or fuzz' >&2; exit 2 ;;
esac
