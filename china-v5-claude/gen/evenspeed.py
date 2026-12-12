"""For rigid motion whose generated frames arrive unevenly (the turning umbrella: every 4th step was ~3x the others,
and the drop phase drifted). Measures the motion of every frame pair in a band, then rebuilds frames at evenly spaced
amounts of motion by bidirectional DIS optical flow between the two real frames that bracket each target.
    python3 gen/evenspeed.py <clip> <first> <count> <y0> <y1> <x0> <x1> [px_per_frame]
    -> gen/retimed/<clip>/000.png ... (1920x1080, graded). The band is in source-clip pixels; the default speed is the
       clip's average (total motion / frames), so the shot keeps the clip's own pace."""
import sys
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
_a=sys.argv;sys.argv=[sys.argv[0]]
import v5b
sys.argv=_a
name=sys.argv[1];first,count=int(sys.argv[2]),int(sys.argv[3]);y0,y1,x0,x1=map(int,sys.argv[4:8])
cap=cv.VideoCapture(str(ROOT/'gen'/'video'/f'{name}.mp4'));F=[]
while True:
    ok,f=cap.read()
    if not ok:break
    F.append(f)
G=[np.ascontiguousarray(cv.cvtColor(f,cv.COLOR_BGR2GRAY)) for f in F]
dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
step=np.array([float(np.median(dis.calc(a,b,None)[y0:y1,x0:x1,0])) for a,b in zip(G[:-1],G[1:])])
D=np.concatenate([[0],np.cumsum(np.abs(step))])           # motion travelled at each source frame
speed=float(sys.argv[8]) if len(sys.argv)>8 else float(D[-1]/(len(D)-1))
h,w=F[0].shape[:2];gx,gy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
def warp(img,fl,a):return cv.remap(img,gx-a*fl[...,0],gy-a*fl[...,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
out=ROOT/'gen'/'retimed'/name;out.mkdir(parents=True,exist_ok=True)
log=[]
for t in range(count):
    target=D[first]+t*speed
    n=int(np.searchsorted(D,target,side='right')-1);n=min(n,len(F)-2)
    a=float((target-D[n])/max(D[n+1]-D[n],1e-6))
    if a<.02:im=F[n].astype(np.float32)
    elif a>.98:im=F[n+1].astype(np.float32)
    else:
        fab=dis.calc(G[n],G[n+1],None);fba=dis.calc(G[n+1],G[n],None)
        im=(1-a)*warp(F[n].astype(np.float32),fab,a)+a*warp(F[n+1].astype(np.float32),fba,1-a)
    log.append((t,n,round(float(a),2)))
    im=cv.resize(cv.cvtColor((im/255).astype(np.float32),cv.COLOR_BGR2RGB),(1920,1080),interpolation=cv.INTER_CUBIC)
    cv.imwrite(str(out/f'{t:03d}.png'),cv.cvtColor(v5b.to8(v5b.grade(np.clip(im,0,1),soften=False)),cv.COLOR_RGB2BGR))
print('speed %.2f px/frame (band)'%speed,'frames (out, src, frac):',log)
