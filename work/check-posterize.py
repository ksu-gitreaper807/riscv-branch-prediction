import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
p=Path.cwd()/'outputs/posterize-demo'
rtl=p.parent/'edge-lcd'
sys.path.insert(0,str(rtl/'host'))
sys.path.insert(0,str(p))
from measure import replay_counts
from verify import CapturedPort
from replay import replay
inputs = [json.loads((p/'results'/f'strip-{k}.json').read_text()) for k in ('threshold','shift')]
req=[]
for tr in inputs:
    req.extend([254,*[(int(e['pc'],16)>>2)%64*2+int(e['taken']) for e in tr['events']],255])
with TemporaryDirectory() as t:
    subprocess.run(['ghdl','-a','--std=93',*[rtl/f for f in ('uart_link.vhd','lcd_16x2.vhd','edge_demo.vhd','tb_live.vhd')]],cwd=t,check=True)
    (Path(t)/'requests.txt').write_text(''.join(f'{v}\n' for v in req))
    subprocess.run(['ghdl','--elab-run','--std=93','tb_live','--assert-level=error'],cwd=t,check=True)
    port=CapturedPort(req,map(int,(Path(t)/'reply.txt').read_text().split()))
    for trace in inputs:
        report=replay(port,trace,'GHDL simulation of EDGE UART pins')
        name='strip-'+trace['kernel']
        assert report['misses']==replay_counts(trace['events'])
        print(name,report['branches'],report['misses'])
        (p/'results'/(name+'-rtl-report.json')).write_text(json.dumps(report,indent=2)+'\n')
    assert next(port.requests,None) is None and next(port.replies,None) is None
