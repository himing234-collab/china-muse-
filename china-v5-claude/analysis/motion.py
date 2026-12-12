"""Frame-by-frame in-shot motion for Opus, Fable, V5b (full film) and V6.
python3 motion.py -> motion.json: per film fps, cuts, and per frame: camera (% of width per second), local (share of textured
pixels that move against the fitted camera), moving (bool). Cut frames are excluded (the pair across a cut is not motion)."""
import json
from pathlib import Path
import numpy as np,cv2 as cv
import measure
from measure import similarity,W,H
HERE=Path(__file__).resolve().parent;WORK=HERE.parent.parent
def films():
    F=measure.films()
    v5b=json.load(open(WORK/'china-v5-claude/timeline-v5b.json'))['shots']
    v4=F['v4']['shots']
    F['v5b']=dict(path=WORK/'china-v5-claude/out/China-V5b-claude-full.mp4',fps=24,
        shots=[s for s in v4 if s[1]<=328]+[(r['start'],r['end'],r.get('plate',r['kind'])) for r in v5b]+[s for s in v4 if s[0]>=477])
    v61=json.load(open(WORK/'china-v5-claude/timeline-v61.json'))['shots']
    F['v61']=dict(path=WORK/'china-v5-claude/out/China-V61-claude.mp4',fps=24,shots=[(r['start'],r['end'],r.get('clip',r.get('plate',r['kind'])).split('/')[-1]) for r in v61])
    v7=json.load(open(WORK/'china-v5-claude/timeline-v7.json'))['shots']
    F['v7']=dict(path=WORK/'china-v5-claude/out/China-V7-claude.mp4',fps=24,shots=[(r['start'],r['end'],r.get('clip',r.get('plate',r['kind'])).split('/')[-1]) for r in v7])
    v71=json.load(open(WORK/'china-v5-claude/timeline-v71.json'))['shots']
    F['v71']=dict(path=WORK/'china-v5-claude/out/China-V71-claude.mp4',fps=24,shots=[(r['start'],r['end'],r.get('clip',r.get('plate',r['kind'])).split('/')[-1]) for r in v71])
    keep=[k for k in ('opus','fable','v5b','v6','v61','v7','v71') if k in F]
    import sys
    if len(sys.argv)>1:keep=[k for k in keep if k in sys.argv[1:]]
    return {k:F[k] for k in keep}
CAM=.35      # % of frame width per second, or % zoom per second
LOC=.03      # share of textured pixels moving on their own
if __name__=='__main__':
    out={}
    for name,f in films().items():
        fps=f['fps'];fr=measure.load(f['path']);g=[cv.cvtColor(x,cv.COLOR_BGR2GRAY) for x in fr]
        starts={a for a,b,_ in f['shots']}
        cam=np.zeros(len(g));loc=np.zeros(len(g));cut=np.zeros(len(g),bool)
        for k in range(1,len(g)):
            if k in starts:cut[k]=True;continue
            s,rot,tx,ty,res,frac=similarity(g[k-1],g[k])
            cam[k]=max(abs(np.log(s))*fps*100,np.hypot(tx,ty)*fps/W*100,abs(np.degrees(rot))*fps)
            loc[k]=frac
        cam[0]=cam[1];loc[0]=loc[1]
        moving=(cam>CAM)|(loc>LOC)
        out[name]=dict(fps=fps,n=len(g),cuts=sorted(starts),camera=np.round(cam,3).tolist(),local=np.round(loc,4).tolist(),moving=moving.tolist(),
                       shots=[dict(a=a,b=b,label=l) for a,b,l in f['shots']])
        print(name,len(g),'frames',f"moving {moving.mean()*100:.0f}%",flush=True)
    old=json.loads((HERE/'motion.json').read_text()) if (HERE/'motion.json').exists() else {}
    old.update(out);(HERE/'motion.json').write_text(json.dumps(old))
