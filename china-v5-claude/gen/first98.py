"""First frames for the V9.8 clips: the stills of three shots exactly as the film frames them (crest on the shared line),
before the grade, so a generated clip can replace the still without any reframing.
    python3 gen/first98.py  ->  gen/first/v98_go.png, v98_fast.png, v98_window.png (1920x1080)"""
import sys
from pathlib import Path
import cv2 as cv,numpy as np
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
_a=sys.argv;sys.argv=[sys.argv[0]]
import v9,v5b,v6
sys.argv=_a
for start,name in ((266,'v98_go'),(279,'v98_fast'),(55,'v98_window')):
    sh=next(r for r in v5b.ROWS if r['start']==start);M,arc,info=v5b.framing(sh)
    img=cv.warpAffine(v6.raw(sh['plate']),M,(v5b.W,v5b.H),flags=cv.INTER_AREA if info['scale']<1 else cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    cv.imwrite(str(ROOT/'gen'/'first'/f'{name}.png'),cv.cvtColor(v5b.to8(img),cv.COLOR_RGB2BGR))
    print(name,sh['plate'],info,'crest',round(float(arc(np.float32([v5b.W*sh.get('xv',.5)]))[0])/v5b.H,3))
