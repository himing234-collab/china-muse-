"""What happens to the eye at every cut: line, attention point, edges, tone, colour, motion, beat, and in-shot glitches.
python3 cuts.py [film...]  ->  cuts.json
Films: opus, fable (25 fps, shot lists from china-reference/analysis/shots.json) and any V-version timeline (24 fps).
Positions are fractions of frame width/height; motion is % of frame width (or % zoom) per second."""
import json,sys,subprocess,tempfile
from pathlib import Path
import numpy as np,cv2 as cv
import measure
from measure import W,H,arc,above_below
HERE=Path(__file__).resolve().parent;WORK=HERE.parent.parent;V5=WORK/'china-v5-claude'

def films():
    ref=json.load(open(WORK/'china-reference/analysis/shots.json'))
    F={k:dict(path=WORK/f'china-reference/{k}.mp4',fps=25,shots=[(r['a'],r['b'],r['l']) for r in ref[k]['rows']]) for k in ('opus','fable')}
    for t in sorted(V5.glob('timeline-v*.json')):
        k=t.stem.split('-')[1];vid=V5/f'out/China-{k.upper()}-claude.mp4'
        if not vid.exists():continue
        sh=json.load(open(t))['shots']
        F[k]=dict(path=vid,fps=24,shots=[(r['start'],r['end'],(r.get('clip') or r.get('plate') or r.get('src') or r['kind']).split('/')[-1]) for r in sh])
    return F

def load(path):
    cap=cv.VideoCapture(str(path));fr=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        fr.append(cv.resize(f,(W,H),interpolation=cv.INTER_AREA))
    return fr

DIS=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)
def flow_fit(a,b):
    """Dense flow a->b, robust similarity fit. Returns (zoom %/frame, tx, ty px/frame, residual magnitude map, residual vectors)."""
    f=DIS.calc(np.ascontiguousarray(a),np.ascontiguousarray(b),None)
    gx=cv.Sobel(a,cv.CV_32F,1,0);gy=cv.Sobel(a,cv.CV_32F,0,1);tex=np.hypot(gx,gy)
    s=(slice(4,H-4,5),slice(4,W-4,5))
    xc=(XX[s]-W/2).ravel().astype(np.float64);yc=(YY[s]-H/2).ravel().astype(np.float64)
    u=f[...,0][s].ravel().astype(np.float64);v=f[...,1][s].ravel().astype(np.float64)
    w=np.clip(tex[s].ravel()/(np.percentile(tex,60)+1e-6),0,1).astype(np.float64)
    n=len(u);A=np.zeros((2*n,4));A[:n,0]=xc;A[:n,1]=-yc;A[:n,2]=1;A[n:,0]=yc;A[n:,1]=xc;A[n:,3]=1
    rhs=np.concatenate([xc+u,yc+v]);ww=np.concatenate([w,w]);p=np.array([1,0,0,0.])
    if w.sum()>20:
        for _ in range(4):
            p,*_=np.linalg.lstsq(A*ww[:,None],rhs*ww,rcond=None)
            r=A@p-rhs;rr=np.hypot(r[:n],r[n:]);k=np.median(rr[w>.3])*2+.3 if (w>.3).any() else 1
            wr=np.clip(k/np.maximum(rr,1e-6),0,1);ww=np.concatenate([w*wr,w*wr])
    a_,b_,tx,ty=p;sc=np.hypot(a_,b_)
    X0=XX-W/2;Y0=YY-H/2
    cu=a_*X0-b_*Y0+tx-X0;cvv=b_*X0+a_*Y0+ty-Y0
    res=np.dstack([f[...,0]-cu,f[...,1]-cvv])
    mag=np.hypot(res[...,0],res[...,1])*(tex>np.percentile(tex,40))
    return (sc-1)*100,tx,ty,mag,res

def saliency(img):
    """Spectral-residual saliency on L, a, b at 128x72, each channel normalised, summed. Returns map at 128x72."""
    sm=cv.resize(img,(128,72),interpolation=cv.INTER_AREA).astype(np.float32)/255
    lab=cv.cvtColor(sm,cv.COLOR_BGR2Lab);S=np.zeros((72,128),np.float32)
    for c in range(3):
        F=np.fft.fft2(lab[...,c]);A=np.log(np.abs(F)+1e-6);P=np.angle(F)
        s=np.abs(np.fft.ifft2(np.exp((A-cv.blur(A,(3,3)))+1j*P)))**2
        s=cv.GaussianBlur(s.astype(np.float32),(0,0),3)
        S+=s/(s.max()+1e-12)*(1 if c==0 else .7)
    return S/S.max()

def attention(img,motion=None):
    S=saliency(img)
    if motion is not None and motion.max()>.6:
        m=cv.resize(motion,(128,72),interpolation=cv.INTER_AREA);m=cv.GaussianBlur(m,(0,0),3);S=.5*S+.5*m/m.max()
    B=cv.GaussianBlur(S,(0,0),5)
    y,x=np.unravel_index(np.argmax(B),B.shape)
    return float(x/127),float(y/71),S

def edge_map(img):
    L=cv.cvtColor(img.astype(np.float32)/255,cv.COLOR_BGR2Lab)[...,0];L=cv.GaussianBlur(L,(0,0),1.5)
    gx=cv.Sobel(L,cv.CV_32F,1,0);gy=cv.Sobel(L,cv.CV_32F,0,1);mag=np.hypot(gx,gy);th=np.arctan2(gy,gx)
    e=(mag>max(np.percentile(mag,96),4.0))
    return e,th

R_EDGE=5  # px at 480 wide, about 1% of the frame width
def edge_match(ea,ta,eb,tb):
    """Share of A's strong edges with a B edge within R_EDGE px and similar orientation, averaged both ways."""
    def one(e1,t1,e2,t2):
        if e1.sum()<30 or e2.sum()<30:return 0.
        d,lab=cv.distanceTransformWithLabels((~e2).astype(np.uint8),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
        idx=np.zeros(lab.max()+1,int)
        # labels index the zero pixels in scan order
        order=np.nonzero((~e2).astype(np.uint8)==0)
        idx[lab[order]]=np.arange(len(order[0]))
        sel=e1&(d<=R_EDGE)
        if not sel.any():return 0.
        near=idx[lab[sel]];th2=t2[order[0][near],order[1][near]]
        ok=np.abs(np.cos(t1[sel]-th2))>.85
        return float(ok.sum()/e1.sum())
    return .5*(one(ea,ta,eb,tb)+one(eb,tb,ea,ta))

def palette(img,k=5):
    sm=cv.resize(img,(96,54),interpolation=cv.INTER_AREA).astype(np.float32)/255
    lab=cv.cvtColor(sm,cv.COLOR_BGR2Lab).reshape(-1,3)
    crit=(cv.TERM_CRITERIA_EPS+cv.TERM_CRITERIA_MAX_ITER,30,.2)
    _,lbl,cen=cv.kmeans(lab.astype(np.float32),k,None,crit,3,cv.KMEANS_PP_CENTERS)
    w=np.bincount(lbl.ravel(),minlength=k)/len(lbl)
    return cen,w

def bridge(pa,pb):
    (ca,wa),(cb,wb)=pa,pb
    best=1e9
    for i in range(len(ca)):
        for j in range(len(cb)):
            if wa[i]>=.08 and wb[j]>=.08:best=min(best,float(np.linalg.norm(ca[i]-cb[j])))
    return best

def audio_onsets(path,fps):
    import librosa
    with tempfile.TemporaryDirectory() as d:
        wav=Path(d)/'a.wav'
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-ac','1','-ar','22050',str(wav)],check=True)
        y,sr=librosa.load(str(wav),sr=22050)
    hop=256;env=librosa.onset.onset_strength(y=y,sr=sr,hop_length=hop)
    on=librosa.onset.onset_detect(onset_envelope=env,sr=sr,hop_length=hop,units='time',backtrack=False)
    env_t=np.arange(len(env))*hop/sr
    strong=on[np.interp(on,env_t,env)>np.percentile(env,90)]
    return on,strong,env,env_t

def run(name,f):
    fr=load(f['path']);fps=f['fps'];g=[cv.cvtColor(x,cv.COLOR_BGR2GRAY) for x in fr];n=len(fr)
    d=np.array([0]+[float(np.mean(cv.absdiff(g[k-1],g[k]))) for k in range(1,n)])
    shots=[s for s in f['shots'] if s[1]-s[0]>=2]
    on,strong,env,env_t=audio_onsets(f['path'],fps)
    cuts=[]
    for i in range(1,len(shots)):
        a0,a1,la=shots[i-1];b0,b1,lb=shots[i];k=b0
        A=fr[k-1];B=fr[k]
        # motion at the end of A and the start of B (two frame pairs each, if the shot is long enough)
        def mot(pairs):
            z=[];x=[];y=[];m=None;loc=[];vec=[]
            for p,q in pairs:
                zz,tx,ty,mag,res=flow_fit(g[p],g[q]);z.append(zz);x.append(tx);y.append(ty)
                mv=mag>.6;loc.append(float(mv.mean()))
                vec.append(res[mv].mean(0) if mv.sum()>50 else np.zeros(2))
                m=mag if m is None else np.maximum(m,mag)
            return dict(zoom=float(np.mean(z)*fps),x=float(np.mean(x)*fps/W*100),y=float(np.mean(y)*fps/W*100),
                        local=float(np.mean(loc)),lvec=(np.mean(vec,0)*fps/W*100).tolist()),m
        pa=[(p-1,p) for p in range(max(a0+1,k-2),k)];pb=[(p,p+1) for p in range(k,min(b1-1,k+2))]
        ma,mapa=mot(pa) if pa else (dict(zoom=0,x=0,y=0,local=0,lvec=[0,0]),None)
        mb,mapb=mot(pb) if pb else (dict(zoom=0,x=0,y=0,local=0,lvec=[0,0]),None)
        arA,arB=arc(A),arc(B)
        upA,dnA=above_below(A,arA);upB,dnB=above_below(B,arB)
        axA,ayA,_=attention(A,mapa);axB,ayB,_=attention(B,mapb)
        eA,tA=edge_map(A);eB,tB=edge_map(B)
        labA=cv.cvtColor(A.astype(np.float32)/255,cv.COLOR_BGR2Lab).reshape(-1,3).mean(0)
        labB=cv.cvtColor(B.astype(np.float32)/255,cv.COLOR_BGR2Lab).reshape(-1,3).mean(0)
        t=k/fps;dist=float(np.min(np.abs(on-t))*1000) if len(on) else 1e9
        dstrong=float(np.min(np.abs(strong-t))*1000) if len(strong) else 1e9
        cuts.append(dict(frame=k,t=round(t,3),a=la,b=lb,durA=(a1-a0)/fps,durB=(b1-b0)/fps,
            crestA=arA['vertex_y'],crestB=arB['vertex_y'],sagA=arA['sag'],sagB=arB['sag'],vxA=arA['vertex_x'],vxB=arB['vertex_x'],
            supA=arA['support'],supB=arB['support'],
            attA=[axA,ayA],attB=[axB,ayB],att_jump=float(np.hypot((axA-axB)*16/9,ayA-ayB)/np.hypot(16/9,1)),
            edge=edge_match(eA,tA,eB,tB),
            L_up=[upA[0],upB[0]],L_dn=[dnA[0],dnB[0]],L=[float(labA[0]),float(labB[0])],
            ab=[labA[1:].tolist(),labB[1:].tolist()],
            bridge=bridge(palette(A),palette(B)),
            motA=ma,motB=mb,
            onset_ms=dist,strong_ms=dstrong,
            cut_diff=float(d[k])))
    # baseline for edge match: non-adjacent shot pairs (mid frames)
    mids=[fr[(a+b)//2] for a,b,_ in shots];em=[edge_map(x) for x in mids];rng=np.random.default_rng(0);base=[]
    for _ in range(120):
        i,j=rng.choice(len(mids),2,replace=False)
        if abs(i-j)>1:base.append(edge_match(*em[i],*em[j]))
    # in-shot glitches: repeated frames inside a moving shot, and jumps (a frame step far above its neighbours)
    glitches=[]
    for a,b,l in shots:
        dd=d[a+1:b]
        if len(dd)<3:continue
        med=float(np.median(dd))
        for j,v in enumerate(dd):
            k=a+1+j
            if med>1.0 and v<.12*med:glitches.append(dict(frame=k,shot=l,kind='repeat',diff=round(float(v),2),median=round(med,2)))
            if v>2.2*med and v>2.5:glitches.append(dict(frame=k,shot=l,kind='jump',diff=round(float(v),2),median=round(med,2)))
    print(name,len(cuts),'cuts',f"edge baseline {np.median(base):.3f}",flush=True)
    return dict(fps=fps,n=n,cuts=cuts,edge_base=float(np.median(base)),glitches=glitches,
                onsets=[round(float(x),3) for x in on],strong=[round(float(x),3) for x in strong],diff=np.round(d,2).tolist())

if __name__=='__main__':
    F=films();sel=sys.argv[1:] or ['opus','fable','v82'];out={}
    p=HERE/'cuts.json';old=json.loads(p.read_text()) if p.exists() else {}
    for k in sel:old[k]=run(k,F[k])
    p.write_text(json.dumps(old,ensure_ascii=False))
