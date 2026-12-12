"""For non-rigid motion (a galloping horse) flow interpolation at arbitrary times ghosts the legs. Instead, keep every
real frame and play the clip on its own 30 fps clock at 24 fps (0.8x speed); only the dropped frames (one in five) are
rebuilt, at the exact midpoint, and where forward and backward flow disagree (legs, occlusions) the pixel comes from
one warped neighbour instead of a blend of two, so nothing is drawn twice.
    python3 gen/fillgaps.py <clip> <first> <count> [jump_phase]  ->  gen/retimed/<clip>/000.png ... (1920x1080, graded)"""
import sys
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
_a=sys.argv;sys.argv=[sys.argv[0]]
import v5b
sys.argv=_a
name,first,count=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);jp=int(sys.argv[4]) if len(sys.argv)>4 else 1
cap=cv.VideoCapture(str(ROOT/'gen'/'video'/f'{name}.mp4'));F=[]
while True:
    ok,f=cap.read()
    if not ok:break
    F.append(f)
h,w=F[0].shape[:2]
s={first:0};n=first
while s[n]<count and n+1<len(F):
    s[n+1]=s[n]+(2 if n%4==jp else 1);n+=1
at={v:k for k,v in s.items()}
G=[np.ascontiguousarray(cv.cvtColor(f,cv.COLOR_BGR2GRAY)) for f in F]
dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
gx,gy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
def warp(img,fl,a):return cv.remap(img,gx-a*fl[...,0],gy-a*fl[...,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
out=ROOT/'gen'/'retimed'/name;out.mkdir(parents=True,exist_ok=True)
made=[]
for t in range(count):
    if t in at:im=F[at[t]].astype(np.float32)
    else:
        a,b=at[t-1],at[t+1]
        fab=dis.calc(G[a],G[b],None);fba=dis.calc(G[b],G[a],None)
        A=F[a].astype(np.float32);B=F[b].astype(np.float32)
        wa=warp(A,fab,.5);wb=warp(B,fba,.5)
        # forward-backward consistency of the flow, sampled at the midpoint positions
        back=cv.remap(fba,gx+fab[...,0],gy+fab[...,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        err=np.hypot(fab[...,0]+back[...,0],fab[...,1]+back[...,1])
        err=warp(err[...,None].repeat(3,2),fab,.5)[...,0]
        trust=np.clip(1-(err-1.5)/3,0,1)
        trust=cv.GaussianBlur(trust,(0,0),2)[...,None]
        im=trust*(.5*wa+.5*wb)+(1-trust)*wa
        made.append(t)
    im=cv.resize(cv.cvtColor((im/255).astype(np.float32),cv.COLOR_BGR2RGB),(1920,1080),interpolation=cv.INTER_CUBIC)
    im=v5b.grade(np.clip(im,0,1),soften=False)
    cv.imwrite(str(out/f'{t:03d}.png'),cv.cvtColor(v5b.to8(im),cv.COLOR_RGB2BGR))
print('real frames',{t:at[t] for t in range(count) if t in at},'rebuilt',made)
