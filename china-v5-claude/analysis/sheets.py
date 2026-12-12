"""Mid-frame of every shot with the detected arc (yellow) and the 0.50 line (cyan)."""
import json,sys
from pathlib import Path
import numpy as np,cv2 as cv
from measure import films,load,W,H
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'measures.json').read_text());F=films()
def draw(img,a,col=(0,230,255)):
    u=np.linspace(-1,1,W);y=(a['crest']+a['tilt']*u+a['sag']*u*u)*H
    pts=np.stack([np.arange(W),y],1).astype(np.int32)
    cv.polylines(img,[pts],False,col,1,cv.LINE_AA);return img
for k in sys.argv[1:]:
    fr=load(F[k]['path']);sh=[s for s in M[k]['shots'] if k!='v5a' or 316<=s['a']<477]
    cols=6;tw,th=320,180;sheet=np.zeros((((len(sh)+cols-1)//cols)*(th+16),cols*tw,3),np.uint8)
    for i,s in enumerate(sh):
        im=fr[(s['a']+s['b'])//2].copy();draw(im,s['arc_mid'])
        cv.line(im,(0,H//2),(W,H//2),(255,255,0),1)
        im=cv.resize(im,(tw,th));x,y=i%cols*tw,i//cols*(th+16)
        sheet[y:y+th,x:x+tw]=im
        cv.putText(sheet,f"{s['a']} {s['sec']:.2f}s v{s['arc_mid']['vertex_y']:.2f} s{s['arc_mid']['sag']:.2f}",(x+3,y+th+12),cv.FONT_HERSHEY_SIMPLEX,.38,(220,220,220),1)
    cv.imwrite(str(HERE/f'arcs-{k}.jpg'),sheet,[cv.IMWRITE_JPEG_QUALITY,82])
