"""V9.8 renderer: v9's machinery on cut_v98. `vpush` gives a clip the slow push fx_still gives a still (about the crest).
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v98.py [--cut cut_v99] [--name v98] | --sheet 60 270 290 ...  (-> study/v98-sheet.jpg)"""
import sys,json,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
import importlib
cut_v98=importlib.import_module(sys.argv[sys.argv.index('--cut')+1] if '--cut' in sys.argv else 'cut_v98')   # --cut cut_v99 renders a later cut
sys.modules['cut_v9']=cut_v98                   # v9 reads cut_v9; cut_v9.py itself stays as V9.7
_argv=sys.argv;sys.argv=[sys.argv[0]]
import v9,v7,v5b
sys.argv=_argv
import numpy as np,cv2 as cv
from v5b import W,H,to8
ROOT=Path(__file__).resolve().parent
_video=v5b.FX['video']
def fx_video(i,k):
    img=_video(i,k);sh=v5b.ROWS[i];p=sh.get('vpush')
    if not p:return img
    t=(k-sh['start'])/max(1,sh['frames']-1);return v7.about(img,1+p*t*t)
v5b.FX['video']=fx_video
_frames=v5b.FX['frames']
def fx_frames(i,k):
    img=_frames(i,k);sh=v5b.ROWS[i];p=sh.get('vpush')
    if not p:return img
    t=(k-sh['start'])/max(1,sh['frames']-1);return v7.about(img,1+p*t*t)
v5b.FX['frames']=fx_frames

# ---------- the words stand on each shot's own arc (as the reference's do), not on one generic bend
from functools import lru_cache
from PIL import Image
from lettering import _master,_SIZE
CY=v5b.CY;MAXTILT=.19                            # slope at the word's ends is capped at about 11 degrees
_word0=v5b.word
@lru_cache(None)
def shot_arc(i):
    """The shot's arc near the crest as y = CY + a (x - x0)^2 in screen px, from its plate's framing; None without one."""
    sh=v5b.ROWS[i]
    try:arc=v5b.framing(sh)[1]
    except (KeyError,TypeError):return None
    x=np.linspace(W*.3,W*.7,21,dtype=np.float32);a,b,c=np.polyfit(x,arc(x),2)
    if a<1e-7:return None
    x0=-b/(2*a);return float(a),float(W-x0 if sh.get('flip') else x0)
def word(k):
    for text,ta,tb in v5b.TITLES:
        if ta<=k<tb:
            i=v5b.shot_of(k);arc=shot_arc(i)
            if arc is None:return _word0(k)
            p=(k-ta)/(tb-ta-1);s0,s1,aspect=_SIZE[text];w=round(s0+(s1-s0)*p);h=round(w*aspect)
            a,x0=arc;a=min(a,MAXTILT/w);xl=(W-w)/2;base=round(CY-13-.012*w)     # the word's foot at the crest, as before
            flat=np.asarray(_master(text).resize((w,h),Image.Resampling.LANCZOS),np.float32)
            drop=a*max((xl-x0)**2,(xl+w-x0)**2)
            bx,by=int(xl-14),int(base-h-10);X,Y=np.meshgrid(np.arange(bx,int(xl+w+14),dtype=np.float32),np.arange(by,int(base+drop+10),dtype=np.float32))
            xu=X.copy()
            for _ in range(3):                                # foot of the perpendicular from each pixel to the baseline curve
                m=2*a*(xu-x0);c=1/np.sqrt(1+m*m);v=(base+a*(xu-x0)**2-Y)*c;xu=X-v*m*c
            cov=cv.remap(flat,xu-xl,h-v-.5,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=0)
            return bx,by,cv.GaussianBlur(cov,(0,0),.72)/255
v5b.word=word
frame=v9.frame

# ---------- a signature in the water under the end title (only for cuts that define CREDIT)
@lru_cache(None)
def _credit(text,size,track=0.):
    """track: extra space between letters, in ems"""
    from PIL import ImageFont,ImageDraw
    f=ImageFont.truetype('/System/Library/Fonts/Times.ttc' if __import__('os').path.exists('/System/Library/Fonts/Times.ttc') else r'C:\Windows\Fonts\times.ttf',size*4);asc,desc=f.getmetrics();x=8.;xs=[]
    for i,ch in enumerate(text):
        xs.append(x);x+=f.getlength(ch)+(f.getlength(text[i:i+2])-f.getlength(ch)-f.getlength(text[i+1]) if i+1<len(text) else 0)+track*size*4
    im=Image.new('L',(int(x-track*size*4)+16,asc+desc+16),0);d=ImageDraw.Draw(im)
    for ch,cx in zip(text,xs):d.text((cx,8),ch,font=f,fill=255)
    return np.asarray(im.resize((im.width//4,im.height//4),Image.Resampling.LANCZOS),np.float32)/255
_finish=v5b.finish
def finish(img,k):
    c=getattr(cut_v98,'CREDIT',None)
    if c and k>=c['start']:
        cov=_credit(c['text'],c['size'],c.get('track',0.))*c['opacity']*float(np.clip((k-c['start'])/c['fade'],0,1))
        h,w=cov.shape;x=round(c['x']*W-w/2);y=round(c['y']*H-h/2);reg=img[y:y+h,x:x+w]
        img[y:y+h,x:x+w]=reg+cov[...,None]*(np.float32(c['ink'])-reg)
    return _finish(img,k)
v5b.finish=finish
def drop_caches():
    """Every clip, plate and layer the renderer has loaded is cached for good; over a whole film that is several GB
    (it pushed this machine into swap). Called at each cut, so only one shot's material is held at a time."""
    import v6,v8
    for m in (v5b,v6,v7,v8,sys.modules[__name__]):
        for f in list(vars(m).values()):
            if hasattr(f,'cache_clear'):f.cache_clear()
if __name__=='__main__':
    a=sys.argv[1:]
    if '--sheet' in a:
        ks=[int(x) for x in a[a.index('--sheet')+1:] if x.isdigit()];tiles=[]
        for n,k in enumerate(ks):
            if n and v5b.shot_of(k)!=v5b.shot_of(ks[n-1]):drop_caches()
            t=cv.resize(to8(frame(k)),(640,360),interpolation=cv.INTER_AREA);cv.line(t,(0,182),(14,182),(255,255,0),2)
            cv.putText(t,str(k),(8,22),cv.FONT_HERSHEY_SIMPLEX,.7,(255,255,0),2);tiles.append(t)
        while len(tiles)%3:tiles.append(np.zeros_like(tiles[0]))
        cv.imwrite(str(ROOT/'study'/'v98-sheet.jpg'),cv.cvtColor(np.vstack([np.hstack(tiles[n:n+3]) for n in range(0,len(tiles),3)]),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,88])
    else:
        name=a[a.index('--name')+1] if '--name' in a else 'v98';path=ROOT/'out'/f'{name}-silent.mp4'
        cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        starts={r['start'] for r in v5b.ROWS}
        for k in range(cut_v98.START,cut_v98.END):
            if k in starts:drop_caches()
            p.stdin.write(to8(frame(k)).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        info=[dict(r,framing=v5b.framing(r)[2] if 'plate' in r else None) for r in v5b.ROWS]
        (ROOT/f'timeline-{name}.json').write_text(json.dumps(dict(fps=24,frames=[cut_v98.START,cut_v98.END],line=v5b.lock.LINE,shots=info),ensure_ascii=False,indent=1)+'\n')
