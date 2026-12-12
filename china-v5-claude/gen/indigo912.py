"""5.42 s, V9.12: the indigo spreading, but only as far as its edge stays one clean arc.
V9.9 ran source frames 0-18 of gen/video/v99_indigo.mp4: by the cut out the fringe had grown feathery tips and the arc read soft.
This takes source frames 1-SRC (frame 0 is the still itself, twice as crisp as what follows: starting on it reads as a focus pop) over the same 25 frames, in-betweens by optical flow (a cross-blend of two frames 3 px apart
doubles the edge), and restores the acutance Seedance loses after its first frame with a light unsharp mask.
    python3 -I gen/indigo912.py [SRC] [DY_fraction]  ->  gen/retimed/v912_indigo/000.png ... 024.png (1920x1080, graded)"""
import sys
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT/'gen'))
import v5b_grade
W,H=1920,1080;N=25
SRC=float(sys.argv[1]) if len(sys.argv)>1 else 9.;DY=round((float(sys.argv[2]) if len(sys.argv)>2 else .0)*H)
cap=cv.VideoCapture(str(ROOT/'gen/video/v99_indigo.mp4'));F=[]
FIRST=1
while len(F)<int(SRC)+2:
    ok,f=cap.read()
    if not ok:break
    F.append(cv.resize(f,(W,H),interpolation=cv.INTER_CUBIC))
dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
G=[cv.cvtColor(f,cv.COLOR_BGR2GRAY) for f in F]
XX,YY=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
def between(n,a):
    if a<1e-6:return F[n].astype(np.float32)
    f01=dis.calc(G[n],G[n+1],None);f10=dis.calc(G[n+1],G[n],None)
    A=cv.remap(F[n],XX-a*f01[...,0],YY-a*f01[...,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT).astype(np.float32)
    B=cv.remap(F[n+1],XX-(1-a)*f10[...,0],YY-(1-a)*f10[...,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT).astype(np.float32)
    return (1-a)*A+a*B
TARGET=24.
def acut(x):return cv.Laplacian(cv.cvtColor(np.clip(x,0,1),cv.COLOR_BGR2GRAY)[430:700,400:1500],cv.CV_32F).var()*255*255
out=ROOT/'gen'/'retimed'/'v912_indigo';out.mkdir(parents=True,exist_ok=True)
for j in range(N):
    t=FIRST+j*(SRC-FIRST)/(N-1);n=min(int(t),len(F)-2);im=between(n,t-n)/255
    # an in-between is softer than a source frame: sharpen each frame to the same measured acutance, or every third frame (a source frame) pops
    hp=im-cv.GaussianBlur(im,(0,0),1.6);g=.6
    for _ in range(6):
        v=acut(im+g*hp);g*=float(np.clip((TARGET/v)**.5,.6,1.6))
    im=im+g*hp
    im=cv.warpAffine(cv.cvtColor(np.clip(im,0,1),cv.COLOR_BGR2RGB),np.float32([[1,0,0],[0,1,DY]]),(W,H),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    im=v5b_grade.grade(np.clip(im,0,1),soften=False)
    cv.imwrite(str(out/f'{j:03d}.png'),cv.cvtColor((np.clip(im,0,1)*255+.5).astype(np.uint8),cv.COLOR_RGB2BGR))
print('wrote',out,'source frames 1-%g, dy %d px'%(SRC,DY))
