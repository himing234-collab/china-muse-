"""Cut pairs from Opus, V5 and V5b side by side (last frame | first frame); cyan = 50.5 % of the height.
python3 analysis/evidence.py -> analysis/差距-剪点对照.jpg"""
import json
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;WORK=HERE.parent.parent
import sys;sys.path.insert(0,str(HERE))
import measure
from measure import arc,W,H
# look for the line near the frame's middle only, the same window for every film
measure.CREST=np.arange(int(.42*H),int(.60*H))
FONT=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',22)
def grab(path,frames):
    cap=cv.VideoCapture(str(path));out={};k=0
    while True:
        ok,f=cap.read()
        if not ok or k>max(frames):break
        if k in frames:out[k]=cv.resize(f,(W,H),interpolation=cv.INTER_AREA)
        k+=1
    return out
ROWS=[('Opus 13.32–14.48 s',WORK/'china-reference/opus.mp4',(333,341,348,356,362)),
      ('V5 第一稿 17.92–19.04 s',WORK/'china-v5-claude/out/China-V5-claude-full.mp4',(430,435,440,445,451)),
      ('V5b 本稿 17.92–19.04 s',WORK/'china-v5-claude/out/China-V5b-claude-full.mp4',(430,435,440,445,451))]
tiles=[]
for title,path,cuts in ROWS:
    need=set();[need.update((c-1,c)) for c in cuts[1:]]
    fr=grab(path,need);row=[]
    for c in cuts[1:]:
        pair=[]
        for k in (c-1,c):
            im=fr[k].copy();cv.line(im,(0,int(.505*H)),(W,int(.505*H)),(255,255,0),1,cv.LINE_AA)
            pair.append(im)
        img=np.hstack([pair[0],np.full((H,4,3),30,np.uint8),pair[1]])
        img=cv.resize(img,(img.shape[1]//2,H//2))
        pil=Image.fromarray(cv.cvtColor(img,cv.COLOR_BGR2RGB))
        row.append(np.asarray(pil))
    band=Image.new('RGB',(sum(r.shape[1] for r in row)+6*(len(row)-1),34),(20,20,20));ImageDraw.Draw(band).text((6,4),title,font=FONT,fill=(235,235,235))
    tiles.append(np.asarray(band));tiles.append(np.hstack(sum([[r,np.full((r.shape[0],6,3),20,np.uint8)] for r in row],[])[:-1]))
Image.fromarray(np.vstack(tiles)).save(HERE/'差距-剪点对照.jpg',quality=88)
