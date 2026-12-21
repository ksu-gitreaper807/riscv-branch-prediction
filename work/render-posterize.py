from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
p=Path('outputs/posterize-demo')
m=json.loads((p/'results/measurements.json').read_text())
im=Image.frombytes('L',(36,48),(p/'board-gray.bin').read_bytes())
palette=im.point(lambda v:(v//64)*85)
canvas=Image.new('RGB',(800,421),'#f7f6f1')
draw=ImageDraw.Draw(canvas)
def label(x,y,text,size=16,bold=False,ink='#202422'):
    style='Bold' if bold else 'Regular'
    draw.text((x,y),text,font=ImageFont.truetype('/usr/share/fonts/noto/NotoSans-'+style+'.ttf',size),fill=ink,stroke_width=0)
label(22,12,'Four-shade preview of the EDGE board',26,True)
for i,(name,photo,key) in enumerate([('Camera input',im,None),('Threshold version',palette,'photo-threshold'),('Shift version',palette,'photo-shift')]):
    x=26+i*260
    label(x,66,name,18,True)
    canvas.paste(photo.resize((180,240),Image.Resampling.NEAREST).convert('RGB'),(x,100))
    if key:
        label(x,350,f"{m[key]['repeat_cycles']:,} Rocket cycles")
        label(x,378,f"{m[key]['model_misses']:,} EDGE model misses")
    else:
        label(x,350,'36 × 48 grayscale pixels')
        label(x,378,'Same input for both runs')
canvas.save(p/'comparison.png')
