"""Frame each video plate on the shared line (crest at 50.5 % of 1080) and save the 1920x1080 first frame Seedance starts from.
python3 gen/firstframes.py  ->  gen/first/<clip>.png"""
import sys,json
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
sys.argv=[sys.argv[0]]
import v5b
from cut_v6 import schedule
def raw(name):
    p=ROOT/(name+'.png') if '/' in name else ROOT/'plates'/f'{name}.png'
    return cv.cvtColor(cv.imread(str(p)),cv.COLOR_BGR2RGB).astype(np.float32)/255
v5b.LOCK.update(json.loads((ROOT/'lock.json').read_text()))
out=ROOT/'gen'/'first';out.mkdir(exist_ok=True)
for r in schedule():
    if r['kind']!='video' or (out/f"{r['clip']}.png").exists():continue
    M,arc,info=v5b.framing(r)
    img=cv.warpAffine(raw(r['plate']),M,(1920,1080),flags=cv.INTER_LANCZOS4,borderMode=cv.BORDER_REFLECT)
    cv.imwrite(str(out/f"{r['clip']}.png"),cv.cvtColor((np.clip(img,0,1)*255+.5).astype(np.uint8),cv.COLOR_RGB2BGR))
    print(r['clip'],{k:round(v,3) for k,v in info.items()},'crest y at centre',round(float(arc(np.float32(960)))/1080,3))
