from pathlib import Path
import csv
p=Path(__file__).resolve().parent
navy,teal,red,gray='#102C46','#007C72','#BB492C','#466078'
def label(x,y,s,size=24,c=navy,w=400):
    svg.append(f'<text x="{x}" y="{y}" fill="{c}" font-family="DejaVu Sans" font-size="{size}" font-weight="{w}">{s}</text>')
def rect(x,y,w,h,c):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{c}"/>')
def start(title,subtitle):
    svg[:]=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 540" width="1280" height="540">']
    rect(0,0,1280,540,'white')
    label(42,65,title,38,navy,700)
    label(43,110,subtitle,23,gray)
def save(name):
    (p/(name+'.svg')).write_text('\n'.join(svg+['</svg>']))
svg=[]
start('The fastest loop still missed seven times','Rocket   /   Same 128 bytes and output in every run   /   Lower values are better')
for x,s in [(42,'Loop'),(335,'Direction misses'),(765,'First-run cycles')]:
    label(x,181,s,25,gray,700)
for i,(r,name,c) in enumerate(zip(list(csv.DictReader((p/'rocket.csv').open())),['Original','Inverted exit','Four-byte groups'],[navy,red,teal])):
    y=250+80*i
    label(42,y,name,26,c,700)
    for x,key,scale in [(335,'direction_misses',40),(765,'first_cycles',0.305)]:
        n=int(r[key])
        rect(x,y-27,n*scale,31,c)
        label(x+n*scale+14,y,f'{n:,}',26,c,700)
label(42,495,'Misses come from cold predictor replay. Cycles come from Rocket simulation.',23,gray)
save('rocket')
start('Why the same branch missed twice','Rocket   /   Original loop at PC 0x8000002C   /   The first outcome changes the next lookup')
for j,(x,h) in enumerate(zip([42,240,472,695,967],['Visit','History','Table index','Prediction','Outcome'])):
    label(x,183,h,25,gray,700)
rows=list(csv.DictReader((p/'history.csv').open()))
for i,k in enumerate([0,1,126,127]):
    r=rows[k]
    c=teal if r['direction_hit']=='True' else red
    y=239+i*59
    rect(38,y-34,1195,48,'#F1F6F8')
    for x,k in zip([48,245,477,700,972],['sequence','history_before','table_index','predicted_taken','taken']):
        v=r[k]
        label(x,y,{'True':'Taken','False':'Fall-through'}.get(v,v),25,c if x>690 else navy,700)
label(42,503,'Visits 3–126 omitted. At the exit, the history and index stay the same but the outcome changes.',22,gray)
save('history')
