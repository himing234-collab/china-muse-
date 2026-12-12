"""Every shot of a film as first | middle | last frame, two shots per row, for reading the whole film at once.
python3 filmsheet.py <film> [rows per sheet]  ->  ../study/film-<film>-N.jpg   (film keys as in cuts.films())"""
import sys
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image,ImageDraw,ImageFont
import cuts as C
HERE=Path(__file__).resolve().parent
FONT=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',16)
TW,TH=318,179
name=sys.argv[1];per=int(sys.argv[2]) if len(sys.argv)>2 else 6
F=C.films()[name];cap=cv.VideoCapture(str(F['path']));fr=[]
while True:
    ok,f=cap.read()
    if not ok:break
    fr.append(cv.resize(f,(TW,TH),interpolation=cv.INTER_AREA))
cells=[]
for i,(a,b,l) in enumerate(F['shots']):
    b=min(b,len(fr));ks=[a,(a+b-1)//2,b-1]
    im=Image.fromarray(np.hstack([fr[k] for k in ks])[...,::-1]);dr=ImageDraw.Draw(im)
    for ox in (0,TW,2*TW):dr.line((ox,.505*TH,ox+10,.505*TH),fill=(255,220,0),width=2)
    lab=Image.new('RGB',(3*TW,24),(20,20,22))
    ImageDraw.Draw(lab).text((5,3),f"{i+1}  {a/F['fps']:.2f}s  {(b-a)/F['fps']:.2f}s  {l}",font=FONT,fill=(230,230,230))
    c=Image.new('RGB',(3*TW+6,TH+24+6),(0,0,0));c.paste(lab,(0,0));c.paste(im,(0,24));cells.append(c)
if len(cells)%2:cells.append(Image.new('RGB',cells[0].size,(0,0,0)))
rows=[np.hstack([np.asarray(cells[i]),np.asarray(cells[i+1])]) for i in range(0,len(cells),2)]
for n in range(0,len(rows),per):
    out=HERE.parent/'study'/f'film-{name}-{n//per+1}.jpg'
    Image.fromarray(np.vstack(rows[n:n+per])).save(out,quality=88);print(out)
