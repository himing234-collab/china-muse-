"""V6 renderer: the whole film (0–576) on one line, built on the V5b machinery (v5b.py).
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v6.py              # out/v6-silent.mp4
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v6.py --stills     # study/v6-stills.jpg, first/mid/last frame of every shot
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v6.py --frames 0 55 80
Per frame: framed plate or generated clip -> shared grade -> motion -> title -> film finish (v5b.finish)."""
import sys,json,subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np,cv2 as cv
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
_argv=sys.argv;sys.argv=[sys.argv[0]]
import v5b
sys.argv=_argv
from v5b import W,H,CY,XX,YY,COLS,LUMA,grade,to8
from cut_v6 import schedule,TITLES,START,END
sys.path.insert(0,str(ROOT.parent/'china-v4'))
from lettering import draw_title

ROWS=schedule()
v5b.ROWS=ROWS
v5b.TITLES=tuple(t for t in TITLES if t[0]!='China')
v5b.LOCK.update(json.loads((ROOT/'lock.json').read_text()))

@lru_cache(None)
def raw(name):
    p=ROOT/(name+'.png') if '/' in name else ROOT/'plates'/f'{name}.png'
    return cv.cvtColor(cv.imread(str(p)),cv.COLOR_BGR2RGB).astype(np.float32)/255
v5b.raw=raw

@lru_cache(None)
def base(i,margin=0):
    """As v5b.base, but downsampling plates are resampled with INTER_AREA."""
    sh=ROWS[i];M,arc,info=v5b.framing(sh,margin)
    flag=cv.INTER_AREA if info['scale']<1 else cv.INTER_CUBIC
    img=cv.warpAffine(raw(sh['plate']),M,(W+2*margin,H+2*margin),flags=flag,borderMode=cv.BORDER_REFLECT)
    img=grade(img)
    if sh.get('dof'):
        yl=arc(np.arange(-margin,W+margin,dtype=np.float32))
        d=np.clip((yl[None,:]-np.arange(H+2*margin,dtype=np.float32)[:,None]+margin-14)/380,0,1)**.8
        img=img+(cv.GaussianBlur(img,(0,0),sh['dof'])-img)*d[...,None]
    return img,arc
v5b.base=base

MARGIN=64
def fx_still(i,k):
    """Inert things stay inert. What may move: the camera (truck, push, a hung object's swing) and the light (glint, glow).
    move: truck = px per second to the right (the picture slides left, as from a slider moving right), push = zoom over the shot,
          swing = degrees of a hung object's sway, glint / glow = a light passing over the object, dust = motes in the air above it."""
    sh=ROWS[i];mv=dict(sh.get('move',{}));mv.setdefault('push',sh.get('push',0))
    t=(k-sh['start'])/max(1,sh['frames']-1);sec=(k-sh['start'])/24-(sh['frames']-1)/48
    if not any(mv.get(x) for x in ('truck','push','swing','glint','glow','dust')):return base(i)[0].copy()
    img,arc=base(i,MARGIN)
    s=1+mv.get('push',0)*t;dx=mv.get('truck',0)*sec
    A=np.float32([[s,0,(W/2+MARGIN)*(1-s)-dx],[0,s,(CY+MARGIN)*(1-s)]])
    if mv.get('swing'):
        R=cv.getRotationMatrix2D((W/2+MARGIN,-1800.),mv['swing']*np.sin(2*np.pi*sec/1.3),1.)
        A=(np.vstack([A,[0,0,1]])@np.vstack([R,[0,0,1]]))[:2].astype(np.float32)
    out=cv.warpAffine(img,A,(W+2*MARGIN,H+2*MARGIN),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)[MARGIN:MARGIN+H,MARGIN:MARGIN+W]
    yl=arc(COLS)
    below=np.clip((YY-yl[None,:])/18,0,1)                # the object, under its rim
    if mv.get('glint'):                                     # a narrow highlight travels along the rim
        x0=W*(-.15+1.3*t);d=YY-yl[None,:]
        band=np.exp(-((XX-x0)/150)**2)*np.exp(-np.maximum(d-10,0)/70)*below
        out=out+(mv['glint']*band)[...,None]*np.float32([1,.93,.82])
    if mv.get('glow'):                                      # light behind a translucent stone passes across it
        x0=W*(-.1+1.2*t)
        band=np.exp(-((XX-x0)/320)**2)*below
        out=out*(1+mv['glow']*band)[...,None]
    if mv.get('dust'):out=dust(out,i,sec,yl,mv['dust'])
    return out

@lru_cache(None)
def motes(i,n=140):
    rng=np.random.default_rng(31+i)
    return dict(x=rng.uniform(-60,W+60,n),y=rng.uniform(.05,.48,n)*H,vx=rng.normal(14,10,n),vy=-rng.uniform(6,22,n),
                r=rng.uniform(.9,2.8,n),a=rng.uniform(.15,.6,n),ph=rng.uniform(0,6.3,n))
def dust(out,i,sec,yl,amp):
    m=motes(i);x=m['x']+m['vx']*sec;y=m['y']+m['vy']*sec
    beam=np.clip(1-np.abs(XX-W*.62)/(W*.32),0,1)**1.5*(YY<yl[None,:])  # a soft shaft of light from upper right
    out=out+(beam*.035*amp)[...,None]*np.float32([1,.95,.86])
    acc=np.zeros((H,W),np.float32)
    for n in range(len(x)):
        if not(0<=x[n]<W and 0<=y[n]<H):continue
        tw=.6+.4*np.sin(m['ph'][n]+sec*7)
        r=int(3*m['r'][n])+2;x0,y0=int(x[n]),int(y[n])
        ys,xs=np.mgrid[max(0,y0-r):min(H,y0+r+1),max(0,x0-r):min(W,x0+r+1)]
        acc[ys,xs]+=np.exp(-((xs-x[n])**2+(ys-y[n])**2)/(2*m['r'][n]**2))*m['a'][n]*tw
    lit=.35+.65*beam
    return out+(np.clip(acc,0,1)*lit*amp)[...,None]*np.float32([1,.96,.88])

# ---------- generated clips
@lru_cache(None)
def clip(name):
    cap=cv.VideoCapture(str(ROOT/'gen'/'video'/f'{name}.mp4'));fr=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        fr.append(f)
    return fr
def clip_in(sh):
    if sh.get('inp') is not None:return sh['inp']
    return json.loads((ROOT/'gen'/'video'/'hits.json').read_text())[sh['clip']]
@lru_cache(maxsize=8)
def clip_frame(name,j):
    f=clip(name)[min(j,len(clip(name))-1)]
    img=cv.cvtColor(f,cv.COLOR_BGR2RGB).astype(np.float32)/255
    if img.shape[:2]!=(H,W):img=cv.resize(img,(W,H),interpolation=cv.INTER_CUBIC)
    return grade(img,soften=False)
def fx_video(i,k):
    sh=ROWS[i];return clip_frame(sh['clip'],clip_in(sh)+k-sh['start']).copy()

# ---------- light through a paper-cut: the paper never moves, the dawn behind it comes up
def fx_window(i,k):
    img,_=base(i);sh=ROWS[i];t=(k-sh['start'])/max(1,sh['frames']-1)
    e=t*t*(3-2*t)
    front=-.25+1.6*e                                    # a neighbour's roof shadow slides off the window, left to right
    lit=np.clip((XX/W-front*1.0+.12*(YY/H))/-.28+.5,0,1)  # 1 = in direct sun
    lum=img@LUMA
    trans=np.clip((lum-.25)/.6,0,1)                     # how much of the pixel is light coming through the paper
    gain=(.70+.30*e)+(.22*lit)*trans
    warm=np.stack([1+.05*lit,1+.0*lit,1-.07*lit],-1)
    return img*gain[...,None]*warm

# ---------- line drawing traced from the same framed picture it cuts to
@lru_cache(None)
def drawing_layers(i):
    sh=ROWS[i];src=sh['src']
    if src.startswith('video:'):
        name,j=src[6:].split('@');img=clip_frame(name,int(j))
    else:img,_=base(i)
    g=cv.cvtColor((img*255).astype(np.uint8),cv.COLOR_RGB2GRAY)
    g=cv.bilateralFilter(g,9,40,7)
    e=cv.Canny(g,40,110)
    e=cv.morphologyEx(e,cv.MORPH_CLOSE,np.ones((3,3),np.uint8))
    n,lab,st,_=cv.connectedComponentsWithStats((e>0).astype(np.uint8),8)
    keep=np.isin(lab,[c for c in range(1,n) if st[c,cv.CC_STAT_AREA]>=60])
    lines=cv.dilate(keep.astype(np.uint8),np.ones((2,2),np.uint8)).astype(np.float32)
    lines=np.clip(cv.GaussianBlur(lines,(0,0),.8)*1.6,0,1)
    rng=np.random.default_rng(4)
    paper=cv.resize(rng.normal(0,1,(68,120)).astype(np.float32),(W,H),interpolation=cv.INTER_CUBIC)
    blue=np.float32([.055,.17,.31])+paper[...,None]*.012
    grid=((np.abs((XX-W/2)%96-48)<.6)|(np.abs((YY-CY)%96-48)<.6)).astype(np.float32)*.07
    return blue,lines,grid
def fx_drawing(i,k):
    blue,lines,grid=drawing_layers(i);sh=ROWS[i];t=(k-sh['start']+1)/max(1,sh['frames']-1)
    reveal=np.clip((t*1.25*W-XX)/90,0,1)               # pen runs left to right
    ink=np.float32([.90,.95,1.])
    out=blue*(1-grid[...,None])+grid[...,None]*ink
    a=(lines*reveal)[...,None]*.92
    return out*(1-a)+ink*a

# ---------- umbrella: the canopy turns, the sun behind it does not
@lru_cache(None)
def umb_split(i):
    img,alpha,run,m=v5b.umb_layers(i)
    lum=np.maximum(img@LUMA,1e-3)
    light=cv.GaussianBlur(lum,(0,0),60)
    tex=img/light[...,None]
    return tex,light,alpha,run,m
def fx_umbrella(i,k):
    tex,light,alpha,run,m=umb_split(i);img=v5b.umb_layers(i)[0];sh=ROWS[i];j=k-sh['start']
    acc=np.zeros((H,W,3),np.float32)
    for sub in (-.2,0,.2):
        R=cv.getRotationMatrix2D(run,-3.4*(j+sub)/(sh['frames']-1),1.)
        rt=cv.warpAffine(tex,R,(W+2*m,H+2*m),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
        ra=cv.warpAffine(alpha,R,(W+2*m,H+2*m),flags=cv.INTER_LINEAR)
        canopy=rt*light[...,None]
        a=np.minimum(alpha,ra)[...,None]
        acc+=(img*(1-a)+canopy*a)[m:m+H,m:m+W]
    return acc/3

v5b.FX.update(still=fx_still,video=fx_video,window=fx_window,drawing=fx_drawing,umbrella=fx_umbrella)

def frame(k,titles=True):
    i=v5b.shot_of(k);sh=ROWS[i];img=v5b.FX[sh['kind']](i,k)
    if titles:
        if any(a<=k<b for w,a,b in v5b.TITLES):img=v5b.title(img,i,k)
        for w,a,b in TITLES:
            if w=='China' and a<=k<b:
                from PIL import Image
                pre=Image.fromarray(to8(img))
                img=np.asarray(draw_title(pre,'China',(k-a)/(b-a-1),k,crest_y=CY/H),np.float32)/255
    return v5b.finish(img,k)

if __name__=='__main__':
    a=sys.argv[1:]
    if '--frames' in a:
        for k in map(int,a[a.index('--frames')+1:]):cv.imwrite(str(ROOT/'study'/f'v6-{k}.png'),cv.cvtColor(to8(frame(k)),cv.COLOR_RGB2BGR))
    elif '--stills' in a:
        only=[r for r in ROWS if r['start']<int(a[a.index('--until')+1])] if '--until' in a else ROWS
        tiles=[]
        for r in only:
            for k in (r['start'],(r['start']+r['end']-1)//2,r['end']-1):
                t=cv.resize(to8(frame(k)),(384,216),interpolation=cv.INTER_AREA)
                cv.putText(t,f"{k} {r.get('clip',r.get('plate',r['kind'])).split('/')[-1]}",(4,14),cv.FONT_HERSHEY_SIMPLEX,.42,(255,255,0),1)
                tiles.append(t)
        rows=[np.hstack(tiles[n:n+6]) for n in range(0,len(tiles)-len(tiles)%6,6)]
        if len(tiles)%6:rows.append(np.hstack(tiles[-(len(tiles)%6):]+[np.zeros_like(tiles[0])]*(6-len(tiles)%6)))
        cv.imwrite(str(ROOT/'study'/'v6-stills.jpg'),cv.cvtColor(np.vstack(rows),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,84])
    else:
        name=a[a.index('--name')+1] if '--name' in a else 'v6'
        (ROOT/'out').mkdir(exist_ok=True);path=ROOT/'out'/f'{name}-silent.mp4'
        cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for k in range(START,END):
            p.stdin.write(to8(frame(k)).tobytes())
            if k in [r['start'] for r in ROWS]:print(k,ROWS[v5b.shot_of(k)].get('clip',ROWS[v5b.shot_of(k)].get('plate','')),flush=True)
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        info=[dict(r,framing=v5b.framing(r)[2] if 'plate' in r else None) for r in ROWS]
        (ROOT/f'timeline-{name}.json').write_text(json.dumps(dict(fps=24,frames=[START,END],line=v5b.lock.LINE,shots=info),ensure_ascii=False,indent=1)+'\n')
