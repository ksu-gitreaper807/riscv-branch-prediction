"""Check poster data and export CSV from the committed measurements. Python 3."""
from pathlib import Path
import csv, json
here = Path(__file__).resolve().parent
out = here.parent / 'outputs'
def load(p):
    return json.loads(p.read_text())
def save(name,rows):
    with (here/name).open('w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
rows=[['version','conditional_branches','direct_jumps','direction_misses','retired_instructions','first_cycles','repeat_cycles']]
for name in ('original','inverted','grouped'):
    d=load(out/'line-count'/(name+'.json'))
    w=d['workload']
    b=[e for e in d['events'] if e['kind']=='branch']
    assert w['program_passed'] and sum(not e['direction_hit'] for e in b)==d['direction_misses']
    rows.append([name,len(b),len(d['events'])-len(b),d['direction_misses'],w['retired_instructions'],w['loop_cycles'],w['warm_cycles']])
    if name=='original':
        cols=['sequence','pc','history_before','table_index','predicted_taken','taken','direction_hit']
        save('history.csv',[cols]+[[e[k] for k in cols] for e in b])
assert rows[1:]==[['original',128,0,7,768,1088,1033],['inverted',128,127,1,895,1196,1157],['grouped',32,0,7,576,687,585]]
save('rocket.csv',rows)
trials=load(out/'line-count/fuzzer/results.json')['trials']
assert len(trials)==128
rows=[['trial','pattern_hex','newlines','original_misses','edited_misses','original_cycles','edited_cycles']]
for t in trials:
    bits=format(int(t['pattern'],16),'032b')[::-1]
    m=2+int(bits[0])+sum(a!=b for a,b in zip(bits,bits[1:]))
    a,b=t['original'],t['edited']
    assert t['lines']==bits.count('0') and m==a['misses'] and b['misses']==2
    rows.append([t['trial'],'0x'+t['pattern'],t['lines'],m,2,a['cycles'],b['cycles']])
save('fuzzer.csv',rows)
for subset,totals in [(trials,(49454,47104)),(trials[4::4],(11665,11408)),(list({t['pattern']:t for t in trials}.values()),(34488,33120))]:
    assert tuple(sum(t[k]['cycles'] for t in subset) for k in ['original','edited'])==totals
    print(len(subset),'pairs',round(100*(1-totals[1]/totals[0]),2),'% fewer cycles')
run=out/'sensor-demo/board-run-0d89Yu'
for version,expected in [('before',(48,18,182,169)),('after',(16,0,416,128))]:
    r=load(run/(version+'-report.json'))
    t=load(run/(version+'-trace.json'))
    assert (r['records'],r['direction_misses'],t['loop_cycles'],t['warm_cycles'])==expected
print('Rocket, fuzzer and sensor checks passed')
