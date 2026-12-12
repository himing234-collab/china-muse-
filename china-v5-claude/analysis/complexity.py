"""Per-shot picture density, colour and the strength of the arc as figure/ground. Adds to measures.json."""
import json
from pathlib import Path
import numpy as np,cv2 as cv
from measure import films,load,W,H
HERE=Path(__file__).resolve().parent
def colorful(img):
    b,g,r=[img[...,i].astype(np.float32) for i in range(3)]
    rg=r-g;yb=.5*(r+g)-b
    return float(np.hypot(rg.std(),yb.std())+.3*np.hypot(rg.mean(),yb.mean()))
def mask_above(a):
    u=np.linspace(-1,1,W);y=(a['crest']+a['tilt']*u+a['sag']*u*u)*H
    return np.arange(H)[:,None]<y[None,:]
def metrics(img,a):
    g=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
    sob=np.hypot(cv.Sobel(g,cv.CV_32F,1,0),cv.Sobel(g,cv.CV_32F,0,1))
    ed=cv.Canny(cv.GaussianBlur(g,(0,0),1.2),60,140)>0
    m=mask_above(a)
    lab=cv.cvtColor(img.astype(np.float32)/255,cv.COLOR_BGR2Lab)
    up=lab[m].mean(0) if m.any() else lab.mean((0,1));dn=lab[~m].mean(0)
    return dict(si=float(sob.std()),edges=float(ed.mean()),edges_up=float(ed[m].mean()) if m.any() else 0.,
                edges_dn=float(ed[~m].mean()),colorful=colorful(img),fg_bg_dE=float(np.linalg.norm(up-dn)),
                luma_up=float(up[0]),luma_dn=float(dn[0]),
                jpeg_kb=len(cv.imencode('.jpg',img,[cv.IMWRITE_JPEG_QUALITY,85])[1])/1024)
if __name__=='__main__':
    p=HERE/'measures.json';M=json.loads(p.read_text());F=films()
    for k,v in M.items():
        fr=load(F[k]['path'])
        for s in v['shots']:
            mid=(s['a']+s['b'])//2
            s['dens']=metrics(fr[mid],s['arc_mid'])
            d=[np.abs(cv.cvtColor(fr[i],cv.COLOR_BGR2GRAY).astype(np.float32)-cv.cvtColor(fr[i-1],cv.COLOR_BGR2GRAY)).mean() for i in range(s['a']+1,s['b'])]
            s['flicker']=float(np.median(d)) if d else 0.
    p.write_text(json.dumps(M,ensure_ascii=False,indent=1))
