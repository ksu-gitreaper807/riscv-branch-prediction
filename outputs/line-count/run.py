from pathlib import Path
import json,sys,tempfile,subprocess
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'outputs/ffmpeg-blackframe'),str(root/'outputs/edge-rocket-lcd/tests')]
from capture import capture
from check import Pins,replay,check_report
base=(root/'outputs/ffmpeg-blackframe/row.S').read_text()
prefix=base[base.index('#include'):base.index('region_begin:')].replace('pixels','text_input')
suffix=base[base.index('region_end:'):].replace('pixels','text_input')
data=Path('sample.txt').read_bytes()
for name,step in [('original',1),('inverted',1),('grouped',4)]:
    body='region_begin:\n'
    for i in range(step):
        body+=f'    lbu t{i+3}, {i}(t0)\n'
    for i in range(step):
        reg=f't{i+3}'
        body+=f'    xori {reg}, {reg}, 10\n    seqz {reg}, {reg}\n    add t2, t2, {reg}\n'
    body+=f'    addi t0, t0, {step}\n'
    body+=('    beq t0, t1, region_end\n    j region_begin\n' if name=='inverted' else '    bne t0, t1, region_begin\n')
    source=prefix+body+suffix
    Path(name+'.S').write_text(source)
    for block in (b'abcd',b'\n\n\n\n',b'a\r\nb',b'a\nb\nlast',data):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            assert len(block)%step==0
            expected=int(subprocess.check_output(['wc','-l'],input=block))
            (folder/'input').write_bytes(block)
            (folder/'fixture.h').write_text(f'#define WIDTH {len(block)}\n#define EXPECTED {expected}\n#define ROW_PATH "{folder}/input"\n')
            src=folder/(name+'.S')
            src.write_text(source)
            trace=capture(Path.home()/'Desktop/chipyard',src,folder,include_jumps=True)
    pins=Pins(root/'work/reviewer-sim/obj/Vedge_rocket')
    try:
        report=replay(pins,trace)
        check_report(report)
    finally:
        pins.proc.stdin.close()
        pins.proc.wait()
    Path(name+'.json').write_text(json.dumps(report,indent=2))
    print(name,expected,trace['loop_cycles'],report['direction_misses'],report['records'],flush=True)
