"""5.42 s, V9.9: the indigo stain visibly spreading (gen/video/v99_indigo.mp4, Seedance 2.0 mini from plates9/ind2_d_framed).
In the clip the dye front climbs about 0.25 % of the frame height per frame, so over a 25-frame shot at full speed it would
leave the shared line by 6 %. The shot takes source frames 0-18 at 0.75x (neighbouring frames are blended: the dye only
grows, nothing moves sideways, so a blend is an in-between density, not a ghost) and sits 1 % lower, so the front crosses
the line in mid-shot: about 2.5 % below it at the cut in, 2.5 % above it at the cut out.
    python3 -I gen/indigo99.py  ->  gen/retimed/v99_indigo/000.png ... 024.png (1920x1080, graded)"""
import sys
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT/'gen'))
import v5b_grade
W,H=1920,1080;N=25;SPEED=.75;DY=round(.010*H)
cap=cv.VideoCapture(str(ROOT/'gen/video/v99_indigo.mp4'));F=[]
while len(F)<int((N-1)*SPEED)+2:
    ok,f=cap.read()
    if not ok:break
    F.append(f.astype(np.float32)/255)
out=ROOT/'gen'/'retimed'/'v99_indigo';out.mkdir(parents=True,exist_ok=True)
for j in range(N):
    t=j*SPEED;n=int(t);a=t-n;im=F[n] if a<1e-6 else (1-a)*F[n]+a*F[n+1]
    im=cv.resize(cv.cvtColor(im,cv.COLOR_BGR2RGB),(W,H),interpolation=cv.INTER_CUBIC)
    im=cv.warpAffine(im,np.float32([[1,0,0],[0,1,DY]]),(W,H),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    im=v5b_grade.grade(np.clip(im,0,1),soften=False)
    cv.imwrite(str(out/f'{j:03d}.png'),cv.cvtColor((np.clip(im,0,1)*255+.5).astype(np.uint8),cv.COLOR_RGB2BGR))
print('wrote',out,'from source frames 0-%d'%int((N-1)*SPEED))
