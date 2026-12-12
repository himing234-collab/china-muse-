"""Where is the line on each side of every cut, across the whole width?
Per column: the three strongest vertical colour edges between 30% and 72% of the height. A RANSAC parabola through them,
scored by edge strength, gives the dominant convex edge. Reported per cut: crest height on both sides, and the mean
vertical gap between the two lines over the middle 90% of the width (the eye follows the line, not just its top).
python3 linecheck.py opus fable v82 [--notext]  ->  lines.json, lines-<film>.jpg
--notext renders V-version frames without titles (via v8.frame) instead of reading the encoded film."""
import json,sys
from pathlib import Path
import numpy as np,cv2 as cv
import cuts as C
HERE=Path(__file__).resolve().parent
W,H=480,270
XS=np.arange(6,W-6,4);U=XS/(W-1)*2-1
def candidates(img):
    lab=cv.cvtColor(cv.GaussianBlur(img,(0,0),2).astype(np.float32)/255,cv.COLOR_BGR2Lab)
    g=np.zeros((H,W),np.float32);g[2:-2]=np.linalg.norm(lab[4:]-lab[:-4],axis=2)
    y0,y1=int(.30*H),int(.72*H);out=[]
    for j,x in enumerate(XS):
        col=g[y0:y1,x-1:x+2].mean(1)
        pk=[p for p in range(1,len(col)-1) if col[p]>=col[p-1] and col[p]>=col[p+1] and col[p]>3]
        for p in sorted(pk,key=lambda p:-col[p])[:3]:out.append((U[j],(y0+p)/H,float(col[p])))
    return np.array(out) if out else np.zeros((0,3))
def fit(img):
    rng=np.random.default_rng(0)
    P=candidates(img)
    if len(P)<10:return None
    u,y,s=P[:,0],P[:,1],P[:,2];best=None
    for _ in range(2500):
        i=rng.choice(len(P),3,replace=False)
        if len(set(np.round(u[i],3)))<3:continue
        a,b,c=np.polyfit(u[i],y[i],2)
        if a<-.02 or a>.6:continue
        uv=np.clip(-b/(2*a),-1,1) if a>1e-4 else 0.;yv=a*uv*uv+b*uv+c
        if not .38<=yv<=.64:continue
        r=np.abs(a*u*u+b*u+c-y);inl=r<3/H
        # one point per column at most
        sc=0;seen=set()
        for k in np.nonzero(inl)[0][np.argsort(-s[inl])]:
            if u[k] in seen:continue
            seen.add(u[k]);sc+=s[k]
        cover=len(seen)/len(XS)
        sc*=cover**.5
        if best is None or sc>best[0]:best=(sc,a,b,c,cover)
    if best is None:return None
    sc,a,b,c,cover=best
    m=np.abs(a*u*u+b*u+c-y)<3/H
    if m.sum()>=6:a,b,c=np.polyfit(u[m],y[m],2)
    uv=np.clip(-b/(2*a),-1,1) if a>1e-4 else 0.
    return dict(a=float(a),b=float(b),c=float(c),crest=float(a*uv*uv+b*uv+c),centre=float(c),vx=float((uv+1)/2),cover=float(cover))
def yline(f,u):return f['a']*u*u+f['b']*u+f['c']
def main():
    a=sys.argv[1:];notext='--notext' in a;names=[x for x in a if not x.startswith('--')]
    F=C.films();out=json.loads((HERE/'lines.json').read_text()) if (HERE/'lines.json').exists() else {}
    for name in names:
        f=F[name];fr=C.load(f['path']);shots=[s for s in f['shots'] if s[1]-s[0]>=2]
        if notext and name.startswith('v'):
            sys.path.insert(0,str(HERE.parent));sys.argv=[sys.argv[0]]
            import v8
            def get(k):return cv.resize(cv.cvtColor(v8.to8(v8.frame(k,titles=False)),cv.COLOR_RGB2BGR),(W,H),interpolation=cv.INTER_AREA)
        else:
            def get(k):return fr[k]
        rows=[];sheet=[]
        uu=np.linspace(-.9,.9,37)
        for i in range(1,len(shots)):
            k=shots[i][0];A,B=get(k-1),get(k);fa,fb=fit(A),fit(B)
            gap=float(np.mean(np.abs(yline(fa,uu)-yline(fb,uu)))*100) if fa and fb else None
            rows.append(dict(frame=k,a=shots[i-1][2],b=shots[i][2],A=fa,B=fb,gap=gap,
                             dcentre=(fb['centre']-fa['centre'])*100 if fa and fb else None))
            ta,tb=[cv.resize(x,(320,180)) for x in (A,B)]
            for t,fz,col in ((ta,fa,(255,230,0)),(tb,fb,(220,60,255))):
                cv.line(t,(0,int(.505*180)),(12,int(.505*180)),(0,255,255),2)
                for g,cc in ((fa,(255,230,0)),(fb,(220,60,255))):
                    if g:
                        pts=np.stack([(uu+1)/2*319,yline(g,uu)*180],1).astype(np.int32);cv.polylines(t,[pts],False,cc,1)
            lab=np.zeros((20,640,3),np.uint8)
            cv.putText(lab,f"{k} {shots[i-1][2][:14]} > {shots[i][2][:14]}  gap {gap if gap is None else round(gap,1)}%H",(4,14),cv.FONT_HERSHEY_SIMPLEX,.45,(230,230,230),1)
            sheet.append(np.vstack([lab,np.hstack([ta,tb])]))
            print(name,k,rows[-1]['a'][:12],'>',rows[-1]['b'][:12],'centre',None if not fa else round(fa['centre']*100,1),'>',None if not fb else round(fb['centre']*100,1),'gap',None if gap is None else round(gap,1),flush=True)
        key=name+('-notext' if notext else '');out[key]=rows
        cols=[np.vstack(sheet[n:n+12]) for n in range(0,len(sheet),12)]
        hmax=max(c.shape[0] for c in cols);cols=[np.vstack([c,np.zeros((hmax-c.shape[0],640,3),np.uint8)]) for c in cols]
        cv.imwrite(str(HERE/f'lines-{key}.jpg'),np.hstack(cols),[cv.IMWRITE_JPEG_QUALITY,80])
    (HERE/'lines.json').write_text(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
