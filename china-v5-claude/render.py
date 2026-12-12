"""Render the V5 trial segment. Run with miniconda python:  python3 render.py [--stills]
Outputs: out/v5-segment-silent.mp4 (frames 328–477 only) and study/stills.jpg."""
import sys,json,subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'china-v4'))
from lettering import draw_title
from cut import schedule,START,END
TITLES=[('more to',328,378),('discover',378,477)]
W,H=1920,1080

@lru_cache(None)
def plate(name):
    return cv.cvtColor(cv.imread(str(ROOT/'plates'/f'{name}.png')),cv.COLOR_BGR2RGB)
@lru_cache(None)
def dish(j):
    return cv.cvtColor(cv.imread(str(ROOT/'blender'/'dish_frames'/f'{j+1:03d}.png')),cv.COLOR_BGR2RGB)

def cover_scale(pw,ph,pivot,at,drift):
    """Smallest scale that keeps the frame covered at both ends of the drift."""
    need=0
    for dx,dy in ((0,0),drift):
        ax,ay=at[0]*W+dx,at[1]*H+dy
        px,py=pivot[0]*pw,pivot[1]*ph
        need=max(need,ax/px,(W-ax)/(pw-px),ay/py,(H-ay)/(ph-py))
    return need

def picture(r,k):
    j=k-r['start'];n=r['frames'];t=j/max(1,n-1)
    if r['plate']=='dish':return dish(min(j,11))
    src=plate(r['plate']);ph,pw=src.shape[:2]
    # the drift is centred on the shot so the pivot passes through `at` mid-shot
    d0=(-r['drift'][0]/2,-r['drift'][1]/2);d1=(r['drift'][0]/2,r['drift'][1]/2)
    base=max(cover_scale(pw,ph,r['pivot'],r['at'],d0),cover_scale(pw,ph,r['pivot'],r['at'],d1))
    s=base*(r['zoom'][0]+(r['zoom'][1]-r['zoom'][0])*t)*(1+r['punch']*np.exp(-j/1.2))
    ax=r['at'][0]*W+d0[0]+(d1[0]-d0[0])*t;ay=r['at'][1]*H+d0[1]+(d1[1]-d0[1])*t
    M=np.float64([[s,0,ax-s*r['pivot'][0]*pw],[0,s,ay-s*r['pivot'][1]*ph]])
    out=cv.warpAffine(src,M,(W,H),flags=cv.INTER_LANCZOS4,borderMode=cv.BORDER_REPLICATE)
    if s>1.25:   # heavier enlargements get a light unsharp so they sit with the sharper plates
        blur=cv.GaussianBlur(out,(0,0),1.4);out=cv.addWeighted(out,1.35,blur,-.35,0)
    return out

def frame(r,k,titles=True):
    im=Image.fromarray(picture(r,k))
    if titles:
        for word,a,b in TITLES:
            if a<=k<b:
                anchor=r.get('title_at',r['at'][1]);p=(k-a)/(b-a-1)
                # V4's ink is translucent. On patterned plates, shade the plate softly under the word first.
                base=np.asarray(im).astype(np.float32);ink=np.asarray(draw_title(im,word,p,k,crest_y=anchor)).astype(np.float32)-base
                m=cv.GaussianBlur(np.abs(ink).max(axis=2)/255,(0,0),16)[...,None]
                m=np.clip(m*2.2,0,1)*r.get('title_shade',.34)
                shaded=base*(1-m) if ink.sum()>0 else base+(255-base)*m
                im=draw_title(Image.fromarray(np.uint8(np.rint(shaded))),word,p,k,crest_y=anchor)
    return im

def stills():
    rows=schedule();cols=5
    sheet=Image.new('RGB',(cols*480,((len(rows)+cols-1)//cols)*270))
    for i,r in enumerate(rows):
        k=r['start']+r['frames']//2
        sheet.paste(frame(r,k).resize((480,270),Image.LANCZOS),(i%cols*480,i//cols*270))
    sheet.save(ROOT/'study'/'stills.jpg',quality=90)

def render():
    (ROOT/'out').mkdir(exist_ok=True)
    path=ROOT/'out'/'v5-segment-silent.mp4'
    cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for r in schedule():
        for k in range(r['start'],r['end']):p.stdin.write(np.asarray(frame(r,k)).tobytes())
    p.stdin.close()
    if p.wait():raise RuntimeError('encoder failed')
    (ROOT/'timeline.json').write_text(json.dumps(dict(fps=24,replaces_v4_frames=[START,END],replaces_v4_seconds=[round(START/24,3),round(END/24,3)],
        shots=schedule()),ensure_ascii=False,indent=1)+'\n')
if __name__=='__main__':
    stills() if '--stills' in sys.argv else render()
