"""Independent reference for row generation, direction misses and transmitted winner."""
import subprocess
from pathlib import Path
import sys, json, statistics

work = Path(sys.argv[1])
log = (work/'test.log').read_text().splitlines()
rows = [line.split() for line in log if line.startswith('ROW ')]
assert len(rows) == 256
state = 0x6145b93e
pattern = 0
trials = []
best = None
for i in range(128):
    expected = 32 - pattern.bit_count()
    data = bytes(65 if pattern & (1 << j) else 10 for j in range(32))
    assert int(subprocess.check_output(["wc","-l"],input=data)) == expected
    # Predict the previous outcome, initially not taken. Loop enters then exits.
    transitions = ((pattern ^ (pattern << 1)) & 0xffffffff).bit_count()
    record = dict(trial=i, pattern=f'{pattern:08x}', lines=expected)
    for mode, name in enumerate(['original','edited']):
        _, index, version, bits, count, branches, misses, cycles = rows[2*i+mode]
        assert (int(index),int(version),int(bits,16)) == (i,mode,pattern)
        assert (int(count),int(branches),int(misses)) == (expected,32 if mode else 64,2 if mode else 2+transitions)
        record[name] = dict(branches=int(branches),misses=int(misses),cycles=int(cycles))
    trials.append(record)
    if best is None or record['original']['misses'] > best['original']['misses']:
        best = record
    if i < 3:
        pattern = [0xffffffff,0xffff0000,0x33333333][i]
    elif i % 4 == 3:
        pattern = state
    else:
        pattern = int(best['pattern'],16) ^ (1 << (state & 31))
    feedback = (state & 0x80200003).bit_count() & 1
    state = ((state << 1) | feedback) & 0xffffffff
a, b = best['original'],best['edited']
uart = f"P={best['pattern'].upper()} M={a['misses']:02X}/{b['misses']:02X} C={a['cycles']:04X}/{b['cycles']:04X}"
board = (work/'board_test.log').read_text()
assert uart in board, board[:200]
assert f"MISSES {a['misses']:02} -> {b['misses']:02} CYC {a['cycles']:04X} > {b['cycles']:04X}h" in board
means = {name: {k: statistics.mean(r[name][k] for r in trials) for k in a} for name in ['original','edited']}
report = dict(backend='Verilator RTL simulation', uart=uart, best=best, means=means, trials=trials)
Path('results.json').write_text(json.dumps(report,indent=2)+'\n')
print(uart, means)
