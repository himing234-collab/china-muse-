"""Measure camera motion, in-shot motion and the arc line, per shot and per cut.
python3 measure.py  ->  measures.json
Units: positions as fractions of frame width/height; motion in % of frame width per second unless noted."""
import json,sys
from pathlib import Path
import numpy as np,cv2 as cv
W,H=480,270
HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent
def films():
    ref=json.load(open(WORK/'china-reference/analysis/shots.json'))
    out={}
    for k in ('opus','fable'):
        out[k]=dict(path=WORK/f'china-reference/{k}.mp4',fps=25,shots=[(r['a'],r['b'],r['l']) for r in ref[k]['rows']])
    v4=json.load(open(WORK/'china-v4/picture-timeline.json'))['shots']
    out['v4']=dict(path=WORK.parent/'outputs/China-V4.mp4',fps=24,shots=[(s['start'],s['end'],Path(s['source'][0]).stem) for s in v4])
    v5=json.load(open(WORK/'china-v5-claude/timeline.json'))['shots']
    mid=[(s['start'],s['end'],s['plate']) for s in v5]
    out['v5a']=dict(path=WORK/'china-v5-claude/out/China-V5-claude-full.mp4',fps=24,
        shots=[s for s in out['v4']['shots'] if s[1]<=328]+mid+[s for s in out['v4']['shots'] if s[0]>=477])
    v5b=json.load(open(WORK/'china-v5-claude/timeline-v5b.json'))['shots']
    out['v5b']=dict(path=WORK/'china-v5-claude/out/China-V5b-claude-full.mp4',fps=24,
        shots=[x for x in out['v4']['shots'] if x[1]<=328]+[(r['start'],r['end'],r.get('plate',r['kind'])) for r in v5b]+[x for x in out['v4']['shots'] if x[0]>=477])
    v6=json.load(open(WORK/'china-v5-claude/timeline-v6.json'))['shots']
    out['v6']=dict(path=WORK/'china-v5-claude/out/China-V6-claude.mp4',fps=24,shots=[(r['start'],r['end'],r.get('clip',r.get('plate',r['kind'])).split('/')[-1]) for r in v6])
    return out

def load(path):
    cap=cv.VideoCapture(str(path));fr=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        fr.append(cv.resize(f,(W,H),interpolation=cv.INTER_AREA))
    return fr

ys,xs=np.mgrid[4:H-4:6,4:W-4:6]
xc,yc=(xs-W/2).ravel().astype(np.float64),(ys-H/2).ravel().astype(np.float64)
def similarity(prev,cur):
    """Fit x'=a x-b y+tx, y'=b x+a y+ty to dense flow. Returns (scale, rot, tx, ty, residual p75 px, moving fraction)."""
    f=cv.calcOpticalFlowFarneback(prev,cur,None,.5,4,21,3,7,1.5,0)
    u=f[ys,xs,0].ravel().astype(np.float64);v=f[ys,xs,1].ravel().astype(np.float64)
    gx=cv.Sobel(prev,cv.CV_32F,1,0);gy=cv.Sobel(prev,cv.CV_32F,0,1)
    tex=np.hypot(gx,gy)[ys,xs].ravel().astype(np.float64)
    w=np.clip(tex/ (np.percentile(tex,60)+1e-6),0,1)
    if w.sum()<20:return (1,0,0,0,0,0)
    n=len(u);A=np.zeros((2*n,4));A[:n,0]=xc;A[:n,1]=-yc;A[:n,2]=1;A[n:,0]=yc;A[n:,1]=xc;A[n:,3]=1
    b=np.concatenate([xc+u,yc+v]);ww=np.concatenate([w,w])
    for _ in range(4):
        p,*_=np.linalg.lstsq(A*ww[:,None],b*ww,rcond=None)
        r=A@p-b;rr=np.hypot(r[:n],r[n:])
        k=np.median(rr[w>.3])*2+.3
        wr=np.clip(k/np.maximum(rr,1e-6),0,1);ww=np.concatenate([w*wr,w*wr])
    a,bb,tx,ty=p;s=np.hypot(a,bb)
    m=w>.3
    res=np.percentile(rr[m],75) if m.any() else 0
    return (s,np.arctan2(bb,a),tx,ty,res,float(np.mean(rr[m]>.6)) if m.any() else 0)

# arc search grid
U=np.linspace(-.96,.96,61)
COLS=np.rint((U+1)/2*(W-1)).astype(int)
CREST=np.arange(int(.12*H),int(.90*H))
SAG=np.arange(-6,int(.62*H),3)
TILT=np.arange(-30,31,5)
def arc(img):
    b=cv.GaussianBlur(img,(0,0),1.6).astype(np.float32)
    lab=cv.cvtColor(b/255,cv.COLOR_BGR2Lab)
    g=np.linalg.norm(lab[3:]-lab[:-3],axis=2);g=np.pad(g,((2,1),(0,0)))
    g=g[:,COLS];g=g/np.maximum(g.max(axis=0,keepdims=True),4)
    Y=CREST[:,None,None,None]+TILT[None,None,:,None]*U+SAG[None,:,None,None]*U**2
    Yi=np.clip(np.rint(Y).astype(int),0,H-1)
    inside=((Y>=0)&(Y<H)).astype(np.float32)
    sc=(g[Yi,np.arange(len(COLS))]*inside).mean(-1)
    sc=sc-.0006*np.abs(TILT)[None,None,:]
    i=np.unravel_index(np.argmax(sc),sc.shape)
    c,s,t=CREST[i[0]],SAG[i[1]],TILT[i[2]]
    # vertex of y=c+t u+s u^2
    uv=np.clip(-t/(2*s),-1,1) if s>0 else 0.
    return dict(crest=float(c/H),sag=float(s/H),tilt=float(t/H),vertex_x=float((uv+1)/2),vertex_y=float((c+t*uv+s*uv*uv)/H),support=float(sc[i]))

def above_below(img,a):
    y=(a['crest']+a['tilt']*np.linspace(-1,1,W)**1+a['sag']*np.linspace(-1,1,W)**2)*H
    yy=np.arange(H)[:,None];m=yy<y[None,:]
    lab=cv.cvtColor(img.astype(np.float32)/255,cv.COLOR_BGR2Lab)
    up=lab[m].mean(0) if m.any() else lab.mean((0,1));dn=lab[~m].mean(0) if (~m).any() else lab.mean((0,1))
    return up.tolist(),dn.tolist()

def run(name,f):
    fr=load(f['path']);fps=f['fps'];gray=[cv.cvtColor(x,cv.COLOR_BGR2GRAY) for x in fr]
    shots=[]
    for a,b,label in f['shots']:
        if b-a<2:continue
        mot=[similarity(gray[k-1],gray[k]) for k in range(a+1,b)]
        m=np.array(mot)
        logs=np.log(m[:,0]);tx=m[:,2];ty=m[:,3]
        first,last=fr[a],fr[b-1];ar0=arc(first);ar1=arc(last);mid=arc(fr[(a+b)//2])
        up0,dn0=above_below(first,ar0);up1,dn1=above_below(last,ar1)
        shots.append(dict(a=a,b=b,label=label,sec=(b-a)/fps,
            zoom_pct_per_s=float(logs.mean()*fps*100),zoom_total_pct=float((np.exp(logs.sum())-1)*100),
            pan_x_pct_per_s=float(tx.mean()*fps/W*100),pan_y_pct_per_s=float(ty.mean()*fps/W*100),
            rot_deg_per_s=float(np.degrees(m[:,1].mean())*fps),
            local_px75=float(np.median(m[:,4])),local_frac=float(np.median(m[:,5])),
            start_motion=dict(z=float(logs[:3].mean()*fps*100),x=float(tx[:3].mean()*fps/W*100),y=float(ty[:3].mean()*fps/W*100)),
            end_motion=dict(z=float(logs[-3:].mean()*fps*100),x=float(tx[-3:].mean()*fps/W*100),y=float(ty[-3:].mean()*fps/W*100)),
            arc_first=ar0,arc_mid=mid,arc_last=ar1,lab_up_first=up0,lab_dn_first=dn0,lab_up_last=up1,lab_dn_last=dn1,
            sharp=float(cv.Laplacian(gray[(a+b)//2],cv.CV_32F).var())))
        print(name,a,label,f"{shots[-1]['zoom_pct_per_s']:+.1f}%/s z  {shots[-1]['pan_x_pct_per_s']:+.1f} x {shots[-1]['pan_y_pct_per_s']:+.1f} y  local {shots[-1]['local_px75']:.2f}px {shots[-1]['local_frac']:.2f}  crest {ar0['vertex_y']:.2f} sag {ar0['sag']:.2f}",flush=True)
    return dict(fps=fps,n=len(fr),shots=shots)
if __name__=='__main__':
    F=films();out={}
    for k in (sys.argv[1:] or F):out[k]=run(k,F[k])
    p=HERE/'measures.json';old=json.loads(p.read_text()) if p.exists() else {}
    old.update(out);p.write_text(json.dumps(old,ensure_ascii=False,indent=1))
