"""6.46 s: the real 千里江山图 crop is not zoomed; it is washed in (渲染), the way a blue-green landscape is coloured.
At the cut the azurite on the hilltop is already wet on the silk, so the arc is there for the match cut; the wash then
spreads outward from the hilltop through the silk with a feathered wet front, ink strokes arriving half a beat before
the colour, each wash going on pale and deepening as it soaks in. Every pixel shown is the painting's own (or its bare
silk, rebuilt from the empty silk above the hills); nothing is drawn on top.
    python3 gen/qianli_wash.py  ->  gen/qianli_wash/000.png ... 023.png (1920x1080, graded, framed like row 155)"""
import sys,json
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
_a=sys.argv;sys.argv=[sys.argv[0]]
import cut_v9;sys.modules['cut_v8']=cut_v9
import v8,v5b
sys.argv=_a
W,H=1920,1080;N=24
row=next(r for r in v5b.ROWS if r['start']==155)
M,arc,info=v5b.framing(row)
paint=cv.imread(str(ROOT/'plates9/qianli_dome.png')).astype(np.float32)/255
P=cv.warpAffine(paint,M,(W,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)

# bare silk: the painting's own empty silk above the hills, carried down by mirroring the band (warp streaks run vertically,
# so a vertical mirror joins without seams), keeping the silk's real weave, stains and tone
lab=cv.cvtColor(P,cv.COLOR_BGR2Lab)
crest=float(arc(np.float32([W*row.get('xv',.5)]))[0])
b0,b1=int(crest*.12),int(crest*.66)
hb=b1-b0;idx=np.arange(H)
k=np.maximum(idx-b1,0)%(2*hb)
src=np.where(idx<b1,idx,np.where(k<hb,b1-1-k,b0+(k-hb)))
silk=P[src].copy()

# what is pigment, what is ink
silk_lab=cv.cvtColor(silk,cv.COLOR_BGR2Lab)
dE=np.linalg.norm(cv.GaussianBlur(lab,(0,0),1.5)-cv.GaussianBlur(silk_lab,(0,0),1.5),axis=2)
pig=np.clip((dE-6)/10,0,1)
L=lab[...,0];ink=np.clip(((silk_lab[...,0]-L)-14)/14,0,1)*np.clip(1-np.hypot(lab[...,1],lab[...,2])/40,0,1)

# arrival time: geodesic-like distance from the hilltop in a noise-warped plane, so the wet front feathers
rng=np.random.default_rng(7)
def noise(scale,amp):
    n=rng.normal(0,1,(H//scale+2,W//scale+2)).astype(np.float32)
    return cv.resize(cv.GaussianBlur(n,(0,0),1.2),(W,H),interpolation=cv.INTER_CUBIC)*amp
XX,YY=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
wx=XX+noise(60,55)+noise(14,9)+noise(4,2.5);wy=YY+noise(60,55)+noise(14,9)+noise(4,2.5)
xs=np.arange(0,W,8,dtype=np.float32);ys=arc(xs)
seed=np.zeros((H,W),np.uint8)
x0=row.get('xv',.5)*W
for x,y in zip(xs,ys):
    if abs(x-x0)<W*.16:cv.circle(seed,(int(x),int(y)+6),10,255,-1)     # the wet stroke on the hilltop, along the arc
seed&=(pig>.4).astype(np.uint8)*255
d=cv.distanceTransform(255-seed,cv.DIST_L2,5)
dw=cv.remap(d,wx,wy,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
slow=1+.9*(1-pig)                                                     # the wash runs fastest through what will be painted
T=dw*slow;T=T/np.percentile(T,97)
T=cv.GaussianBlur(T,(0,0),1.0)

def ss(x):x=np.clip(x,0,1);return x*x*(3-2*x)
out=ROOT/'gen'/'qianli_wash';out.mkdir(exist_ok=True)
for j in range(N):
    t=.20+.95*ss(j/(N-3))                                             # hilltop already wet at the cut; the wash lands by frame ~19
    wet=ss((t-T)/.10)                                                 # where the wash has arrived
    deep=.50+.50*ss((t-T-.03)/.25)                                    # each wash goes on pale and deepens as it soaks in
    rim=np.exp(-((t-T)/.022)**2)*(t>T-.01)                            # pigment gathers at the wet front
    a=(wet*deep)[...,None]
    img=silk*(1-a)+P*a
    img=img*(1-.07*rim[...,None]*pig[...,None])
    inkon=ss((t+.06-T)/.05)[...,None]*ink[...,None]                   # ink strokes half a beat ahead of the colour
    img=img*(1-inkon)+P*inkon
    img=v5b.grade(cv.cvtColor(np.clip(img,0,1).astype(np.float32),cv.COLOR_BGR2RGB))
    cv.imwrite(str(out/f'{j:03d}.png'),cv.cvtColor(v5b.to8(img),cv.COLOR_RGB2BGR))
print('wrote',out,'crest',round(crest/H,3))
