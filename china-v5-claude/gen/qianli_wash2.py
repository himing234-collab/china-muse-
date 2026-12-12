"""6.46 s, V9.8: the wash-in of gen/qianli_wash.py on the 153,767 x 6,110 Commons scan (王希孟千里江山图卷.png, public domain),
framed closer: the round blue hill and the green slope beside it carry the arc across the whole frame, and the scan is
shown below its own resolution, so the brushwork and the silk are sharp.
    python3 -I gen/qianli_wash2.py  ->  gen/qianli_wash2/000.png ... 023.png  (1920x1080, graded)
Source: dl/qianli_hi/hill_19230_32700.png, scan columns 19,230-32,700, cut on another machine (README, V9.8)."""
import sys,json
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'gen'))
import lock
W,H=1920,1080;CY=lock.LINE*H;N=24
S=.86                    # screen px per scan px
XV=.52                   # where the hill's top sits across the frame
loc=json.loads((ROOT/'dl/qianli_hi/locate.json').read_text())
hi=cv.imread(str(ROOT/'dl/qianli_hi/hill_19230_32700.png'))
# the top of the blue hill: highest strongly blue pixel near the place the old plate was matched to
x0,y0=int(loc['hx'])-200,int(loc['hy'])-500;win=hi[y0:y0+1200,x0:x0+1400]
lab=cv.cvtColor(cv.GaussianBlur(win,(0,0),3).astype(np.float32)/255,cv.COLOR_BGR2Lab)
blue=(lab[...,2]<-10).astype(np.uint8);blue=cv.morphologyEx(blue,cv.MORPH_OPEN,np.ones((9,9),np.uint8))
top=np.where(blue.any(0),blue.argmax(0),10**6).astype(np.float32);top=np.minimum(top,cv.blur(top[None],(81,1))[0]+40)
px=int(np.argmin(cv.blur(top[None],(121,1))[0]));PX,PY=x0+px,y0+float(top[max(0,px-60):px+60].min())
rx,ry=PX-XV*W/S,PY-CY/S;rw,rh=W/S,H/S
P=cv.resize(hi[int(round(ry)):int(round(ry+rh)),int(round(rx)):int(round(rx+rw))],(W,H),interpolation=cv.INTER_AREA).astype(np.float32)/255
print('hill top in crop',PX,round(PY),'frame rect',round(rx),round(ry),round(rw),round(rh))
del hi
# bare silk: the painting's own empty silk above the far hills, carried down by mirroring the band (see qianli_wash.py)
crest=CY;b0,b1=14,270                    # rows 14-270 are plain silk; the old repair seams start just below
hb=b1-b0;idx=np.arange(H);k=np.maximum(idx-b1,0)%(2*hb)
silk=P[np.where(idx<b1,idx,np.where(k<hb,b1-1-k,b0+(k-hb)))].copy()
labP=cv.cvtColor(P,cv.COLOR_BGR2Lab);labS=cv.cvtColor(silk,cv.COLOR_BGR2Lab)
dE=np.linalg.norm(cv.GaussianBlur(labP,(0,0),2.5)-cv.GaussianBlur(labS,(0,0),2.5),axis=2)
pig=np.clip((dE-6)/10,0,1)
ink=np.clip(((labS[...,0]-labP[...,0])-14)/14,0,1)*np.clip(1-np.hypot(labP[...,1],labP[...,2])/40,0,1)
# the wet stroke at the cut: the upper edge of the blue hill, a third of the frame wide
B=(cv.GaussianBlur(labP,(0,0),2)[...,2]<-10).astype(np.uint8);B=cv.morphologyEx(B,cv.MORPH_OPEN,np.ones((7,7),np.uint8))
edge=np.where(B.any(0),B.argmax(0),H)
seed=np.zeros((H,W),np.uint8);xc=XV*W
for x in range(int(xc-.17*W),int(xc+.17*W)):
    if edge[x]<H:seed[edge[x]:edge[x]+22,x]=255
seed=cv.GaussianBlur(seed,(0,0),3);seed=(seed>90).astype(np.uint8)*255
rng=np.random.default_rng(7)
def noise(scale,amp):
    n=rng.normal(0,1,(H//scale+2,W//scale+2)).astype(np.float32)
    return cv.resize(cv.GaussianBlur(n,(0,0),1.2),(W,H),interpolation=cv.INTER_CUBIC)*amp
XX,YY=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
wx=XX+noise(60,55)+noise(14,9)+noise(4,2.5);wy=YY+noise(60,55)+noise(14,9)+noise(4,2.5)
d=cv.remap(cv.distanceTransform(255-seed,cv.DIST_L2,5),wx,wy,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
T=d*(1+.9*(1-pig));T=cv.GaussianBlur(T/np.percentile(T,97),(0,0),1.0)   # the wash runs fastest through what will be painted
def ss(x):x=np.clip(x,0,1);return x*x*(3-2*x)
import v5b_grade
out=ROOT/'gen'/'qianli_wash2';out.mkdir(exist_ok=True)
for j in range(N):
    t=.20+.95*ss(j/(N-3))
    wet=ss((t-T)/.10);deep=.50+.50*ss((t-T-.03)/.25);rim=np.exp(-((t-T)/.022)**2)*(t>T-.01)
    a=(wet*deep)[...,None];img=silk*(1-a)+P*a
    img=img*(1-.07*rim[...,None]*pig[...,None])
    inkon=ss((t+.06-T)/.05)[...,None]*ink[...,None];img=img*(1-inkon)+P*inkon
    img=v5b_grade.grade(cv.cvtColor(np.clip(img,0,1).astype(np.float32),cv.COLOR_BGR2RGB),soften=False)
    cv.imwrite(str(out/f'{j:03d}.png'),cv.cvtColor((np.clip(img,0,1)*255+.5).astype(np.uint8),cv.COLOR_RGB2BGR))
print('wrote',out)
