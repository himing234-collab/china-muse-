"""8.50 s: the jade bi, now a disc so large that only its gentle upper rim crosses the frame (plates9/jade_a, Seedream).
The light is V4's: a soft green transmission spot travels along the rim from left to right, spilling over the edge
(port of china-v4/picture.py jade_plate, same timing as the V4 frames 334-345 the user liked).
    python3 gen/jade9.py  ->  gen/jade9/000.png ... 011.png (1920x1080, graded, crest on the shared line)"""
import sys,json
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
_a=sys.argv;sys.argv=[sys.argv[0]]
import v5b
sys.argv=_a
v5b.LOCK.update(json.loads((ROOT/'lock.json').read_text()))
SH=dict(plate='plates9/jade_a',sag=.15,smax=1.35)

def sweep(t):return .395+.178*(.25*t+.75*t*t*(3-2*t))
def jade_plate(im,t):
    luma=cv.cvtColor(im,cv.COLOR_RGB2GRAY);x=np.arange(1920,dtype='float32')
    on=luma[440:810]>38
    rim=np.where(on.any(axis=0),440+on.argmax(axis=0),810)
    rim=cv.GaussianBlur(rim[None,:].astype('float32'),(17,1),3)[0]
    col=np.arange(1920)
    minerals=luma[np.minimum(1079,rim.astype(int)+15),col].astype('float32')
    grain=cv.GaussianBlur(minerals[None,:],(61,1),13)[0]
    z=rim[None,:]-np.arange(1080,dtype='float32')[:,None]
    centre=960+2.2*(70+860*sweep(t)-480)
    span=97+10*np.sin(t*np.pi)
    axis=(x-centre+.18*z)/span
    fall=np.exp(-np.maximum(z,0)**1.3/203)*np.exp(-np.maximum(-z,0)/26)
    lobe=np.exp(-axis**2)*fall
    vein=(.76+.24*np.clip((grain-90)/120,0,1))[None,:]
    inner=.42*np.exp(-(axis/1.6)**2)*np.exp(-np.maximum(-z,0)/260)*(z<0)    # the light behind the disc shows through the stone below the rim
    strength=(lobe+inner)*vein*(.84+.16*np.sin(np.pi*t))
    wing=np.exp(-((x-centre+34+.52*z)/70)**2)*np.exp(-np.maximum(z,0)/44-np.maximum(-z,0)/22)
    spill=strength[:,:,None]*np.array([113,148,77],dtype='float32')+wing[:,:,None]*np.array([21,11,5],dtype='float32')
    return np.uint8(np.clip(im+(1-im.astype('float32')/255)*spill,0,255))

M,arc,info=v5b.framing(SH);print('framing',info)
raw=cv.cvtColor(cv.imread(str(ROOT/'plates9/jade_a.png')),cv.COLOR_BGR2RGB)
base=cv.warpAffine(raw,M,(1920,1080),flags=cv.INTER_LANCZOS4,borderMode=cv.BORDER_REFLECT)
# the case light is dimmed so the light coming through the stone carries the shot, as in V4
base=np.uint8(np.clip(base.astype(np.float32)*float(sys.argv[1]) if len(sys.argv)>1 else base.astype(np.float32)*.5,0,255))
out=ROOT/'gen'/'jade9';out.mkdir(exist_ok=True)
for j in range(12):
    im=jade_plate(base,(6+j)/24).astype(np.float32)/255
    im=v5b.grade(im,soften=False)
    cv.imwrite(str(out/f'{j:03d}.png'),cv.cvtColor(v5b.to8(im),cv.COLOR_RGB2BGR))
print('wrote',out)
