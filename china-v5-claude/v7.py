"""V7 renderer: V6 with a middle section built from different visual media, each with its own kind of motion.
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v7.py                 # out/v7-silent.mp4
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v7.py --frames 160 207 # study/v7-<k>.png
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v7.py --sheet 155 330  # study/v7-sheet.jpg, every 2nd frame in the range
Motion is physical: a scroll is unrolled, a sample stage turns, bone cracks under heat, the sky turns, a plume rises,
the Earth climbs, a camera whips, a gong is struck. Objects never warp."""
import sys,json,subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np,cv2 as cv
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
_argv=sys.argv;sys.argv=[sys.argv[0]]
import v5b,v6
sys.argv=_argv
from v5b import W,H,CY,XX,YY,COLS,LUMA,to8,splat
from cut_v7 import schedule,TITLES,START,END

ROWS=schedule()
v5b.ROWS=ROWS;v6.ROWS=ROWS
v5b.LOCK.update(json.loads((ROOT/'lock.json').read_text()))
base=v6.base
def ease(t):return t*t*(3-2*t)
def ease_out(t):return 1-(1-t)**3
def tt(i,k):
    sh=ROWS[i];return (k-sh['start'])/max(1,sh['frames']-1),k-sh['start']
def about(img,s,ang=0,cx=W/2,cy=CY,dx=0,dy=0,flag=cv.INTER_CUBIC):
    M=cv.getRotationMatrix2D((cx,cy),ang,s);M[0,2]+=dx;M[1,2]+=dy
    return cv.warpAffine(img,M,(W,H),flags=flag,borderMode=cv.BORDER_REFLECT)
def centre_of_curvature(arc):
    """Fit y = c + a (x - x0)^2 near the crest; the circle through it has radius 1/(2a)."""
    x=np.linspace(W*.2,W*.8,25);y=arc(x.astype(np.float32))
    a,b,c=np.polyfit(x,y,2);x0=-b/(2*a);r=1/(2*abs(a)) if abs(a)>1e-7 else 1e6
    return float(x0),float(c-b*b/(4*a)+r),float(r)

def fx_still(i,k):
    sh=ROWS[i];mv=sh.get('move',{})
    if 'zoom' not in mv:return v6.fx_still(i,k)
    t,_=tt(i,k);s0,s1=mv['zoom']
    e=t*t if s1>s0 else ease_out(t)                       # pushes accelerate in, pulls decelerate out
    return about(base(i)[0],s0+(s1-s0)*e)

# ---------- a handscroll unrolled to the left: the painting stays, the roller travels
@lru_cache(None)
def table():
    rng=np.random.default_rng(8)
    g=cv.resize(rng.normal(0,1,(H//8,W//2)).astype(np.float32),(W,H),interpolation=cv.INTER_CUBIC)
    streak=cv.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),sigmaX=40,sigmaY=1.2)
    wood=np.float32([.16,.085,.055])*(1+.18*g[...,None]+.35*streak[...,None])
    return np.clip(wood,0,1)
def fx_scroll(i,k):
    img,_=base(i);t,_=tt(i,k);acc=np.zeros_like(img)
    for sub in (-.33,0,.33):
        u=np.clip(t+sub/ROWS[i]['frames'],0,1);xr=W*(.40-.52*(.35*u+.65*ease(u)));rw=74   # the crest is already unrolled at the cut
        u2=(XX-xr)/(rw/2)
        reveal=np.clip((XX-(xr+rw/2))/3,0,1)[...,None]
        shade=np.exp(-np.maximum(XX-(xr+rw/2),0)/60)*.35        # the roller's shadow on the silk
        out=table()*(1-reveal)+img*reveal*(1-shade[...,None])
        on=(np.abs(u2)<=1)
        cyl=np.sqrt(np.clip(1-u2**2,0,1))
        silk=np.float32([.62,.50,.36])*(.35+.75*cyl[...,None])+np.float32([1,.95,.85])*(.25*np.exp(-((u2+.35)/.12)**2))[...,None]
        rings=(.92+.08*np.sin(u2*31))[...,None]
        out=np.where(on[...,None],silk*rings,out)
        acc+=out
    return acc/3

# ---------- polarized light: the stage turns, the interference colours change with it
@lru_cache(None)
def polar_layers(i):
    img,arc=base(i);cx,cy,r=centre_of_curvature(arc)
    hsv=cv.cvtColor(np.ascontiguousarray(img),cv.COLOR_RGB2HSV)
    return img,hsv,(cx,cy)
def fx_polar(i,k):
    img,hsv,(cx,cy)=polar_layers(i);t,_=tt(i,k)
    th=-3+6*t
    h=hsv.copy();h[...,0]=(h[...,0]+150*t)%360
    rgb=cv.cvtColor(h,cv.COLOR_HSV2RGB)
    gain=.62+.38*np.sin(np.radians(2*(th*6+30)))**2           # extinction comes and goes as the fibres turn
    return about(rgb*gain,1.10+.03*t,th,W/2,CY)

# ---------- divination: heat at the drilled pits, cracks run, smoke rises
@lru_cache(None)
def cracks(i):
    img,arc=base(i);yl=arc(COLS);rng=np.random.default_rng(12);segs=[]
    seeds=[(W*.46,yl[int(W*.46)]+70),(W*.58,yl[int(W*.58)]+120)]
    def grow(x,y,ang,birth,depth,length):
        n=int(length/9)
        for s in range(n):
            ang+=rng.normal(0,.35);nx,ny=x+9*np.cos(ang),y+9*np.sin(ang)
            if ny<yl[int(np.clip(nx,0,W-1))]+12 or not(0<nx<W and ny<H+20):break
            b=birth+s/n*(.75 if depth==0 else .45);segs.append((x,y,nx,ny,b,depth));x,y=nx,ny
            if rng.random()<.11 and depth<2:grow(x,y,ang+rng.choice([-1,1])*rng.uniform(.6,1.1),b,depth+1,length*.5)
    for sx,sy in seeds:
        for a in (np.pi/2+.9,np.pi/2-.9,.15,np.pi-.15):grow(sx,sy,a+rng.normal(0,.2),0.,0,rng.uniform(260,520))
    return seeds,segs,yl
def fx_crack(i,k):
    img,_=base(i);t,j=tt(i,k);seeds,segs,yl=cracks(i);out=img.copy()
    ink=np.zeros((H,W),np.uint8);hot=np.zeros((H,W),np.uint8)
    for x0,y0,x1,y1,b,d in segs:
        if b<=t*1.05:
            w=3 if d==0 else 2
            cv.line(ink,(int(x0*4),int(y0*4)),(int(x1*4),int(y1*4)),255,w,cv.LINE_AA,shift=2)
            if t*1.05-b<.12:cv.line(hot,(int(x0*4),int(y0*4)),(int(x1*4),int(y1*4)),255,w+3,cv.LINE_AA,shift=2)
    a=cv.GaussianBlur(ink.astype(np.float32)/255,(0,0),.7)[...,None]
    out=out*(1-.85*a)+np.float32([.10,.05,.03])*.85*a
    glow=cv.GaussianBlur(hot.astype(np.float32)/255,(0,0),4)[...,None]
    out=out+glow*np.float32([1.,.45,.12])*.9
    for sx,sy in seeds:
        splat(out,sx,sy,14,(1,.42,.1),.55*(.6+.4*np.sin(j*1.7)))
        for m in range(10):                                   # smoke leaves the pit and climbs past the rim
            p=(j*.9+m*1.3)%12;x=sx+6*np.sin(m*2.1+p*.6);y=sy-28*p
            splat(out,x,y,12+4*p,(.78,.74,.70),.11*np.exp(-p/10))
    return out

# ---------- the star chart turns about the pole; constellation lines are drawn
@lru_cache(None)
def star_layers(i):
    img,arc=base(i);cx,cy,r=centre_of_curvature(arc);yl=arc(COLS)
    g=(img@LUMA).astype(np.float32);hp=g-cv.GaussianBlur(g,(0,0),6)
    pk=(hp==cv.dilate(hp,np.ones((15,15),np.uint8)))&(hp>.12)&(YY>yl[None,:]+8)
    ys,xs=np.nonzero(pk);v=hp[ys,xs];o=np.argsort(-v)[:70];pts=np.stack([xs[o],ys[o]],1).astype(np.float32)
    edges=[]
    for a in range(len(pts)):
        d=np.hypot(*(pts-pts[a]).T);nb=np.argsort(d)[1:3]
        for b in nb:
            if 40<d[b]<230 and (b,a) not in edges:edges.append((a,b))
    ang=np.arctan2(pts[:,1]-cy,pts[:,0]-cx)
    edges.sort(key=lambda e:ang[e[0]])
    return img,pts,edges,(cx,cy)
def fx_stars(i,k):
    img,pts,edges,(cx,cy)=star_layers(i);t,j=tt(i,k)
    th=-4+8*t
    out=about(img,1.,th,cx,min(cy,9000))
    M=cv.getRotationMatrix2D((cx,min(cy,9000)),th,1.);p=pts@M[:,:2].T+M[:,2]
    lay=np.zeros((H,W),np.uint8);n=int(len(edges)*min(1,t*1.15+.12))
    for a,b in edges[:n]:cv.line(lay,(int(p[a,0]*4),int(p[a,1]*4)),(int(p[b,0]*4),int(p[b,1]*4)),255,2,cv.LINE_AA,shift=2)
    l=lay.astype(np.float32)/255
    out=out+(cv.GaussianBlur(l,(0,0),3)*.35+l*.75)[...,None]*np.float32([.85,.92,1.])
    rng=np.random.default_rng(j)
    for (x,y),ph in zip(p,np.random.default_rng(3).uniform(0,6.3,len(p))):
        splat(out,x,y,2.2,(1,1,1),.35+.35*np.sin(ph+j*1.9))
    return out

# ---------- thermal: the teapot holds its heat, the plume rises
@lru_cache(None)
def heat_layers(i):
    img,arc=base(i);yl=arc(COLS)
    rng=np.random.default_rng(5);nz=[cv.resize(rng.normal(0,1,(9,16)).astype(np.float32),(W,H),interpolation=cv.INTER_CUBIC) for _ in range(4)]
    return img,yl,nz
def fx_heat(i,k):
    img,yl,nz=heat_layers(i);t,j=tt(i,k);sec=j/24
    lift=320*sec
    wob=8*(nz[0]*np.cos(sec*5)+nz[1]*np.sin(sec*5))
    ysrc=np.minimum(YY+lift+6*(nz[2]*np.cos(sec*4)+nz[3]*np.sin(sec*4)),yl[None,:]-10)
    plume=cv.remap(img,(XX+wob).astype(np.float32),ysrc.astype(np.float32),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    above=cv.GaussianBlur((YY<yl[None,:]-6).astype(np.float32),(0,0),6)[...,None]
    pot=img*(1+.06*np.sin(sec*14))
    return pot*(1-above)+plume*above

# ---------- Earthrise over the lunar horizon
@lru_cache(None)
def earth_layers(i):
    img,arc=base(i);yl=arc(COLS);lum=img@LUMA
    m=((lum>.08)&(YY<yl[None,:]-10)).astype(np.uint8)
    n,lab,st,cen=cv.connectedComponentsWithStats(m,8)
    big=1+int(np.argmax(st[1:,cv.CC_STAT_AREA])) if n>1 else 0
    e=cv.dilate((lab==big).astype(np.uint8),np.ones((9,9),np.uint8)).astype(np.float32)
    sky=np.float32(np.median(img[(YY<yl[None,:]-30)&(e<.5)],axis=0))
    clean=img*(1-e[...,None])+sky*e[...,None]
    x,y,w,h=st[big,:4];pad=8
    sprite=img[max(0,y-pad):y+h+pad,max(0,x-pad):x+w+pad];alpha=e[max(0,y-pad):y+h+pad,max(0,x-pad):x+w+pad]
    return clean,sprite,alpha,yl
def fx_earthrise(i,k):
    clean,sprite,alpha,yl=earth_layers(i);t,_=tt(i,k)
    S=4.2;sh,sw=sprite.shape[:2];R=sh*S/2
    big=cv.resize(sprite,(int(sw*S),int(sh*S)),interpolation=cv.INTER_CUBIC);ab=cv.resize(alpha,(int(sw*S),int(sh*S)),interpolation=cv.INTER_LINEAR)
    cx=W*.64;hz=float(yl[int(cx)])
    cy=hz+R*.55-R*1.05*ease(t)                         # rises from behind the horizon
    canvas=np.zeros_like(clean);acan=np.zeros((H,W),np.float32)
    x0,y0=int(cx-big.shape[1]/2),int(cy-big.shape[0]/2)
    xs,ys=max(0,x0),max(0,y0);xe,ye=min(W,x0+big.shape[1]),min(H,y0+big.shape[0])
    if xe>xs and ye>ys:
        canvas[ys:ye,xs:xe]=big[ys-y0:ye-y0,xs-x0:xe-x0];acan[ys:ye,xs:xe]=ab[ys-y0:ye-y0,xs-x0:xe-x0]
    acan*=cv.GaussianBlur((YY<yl[None,:]).astype(np.float32),(0,0),1.)   # the ground hides its lower part
    out=clean*(1-acan[...,None])+canvas*acan[...,None]
    return about(out,1+.025*t)

# ---------- whip pan: the camera swings in from the left and lands
def fx_whip(i,k):
    img,_=base(i);t,j=tt(i,k);acc=np.zeros_like(img);n=9
    for s in range(n):
        u=np.clip((j+(s/(n-1)-.5)*.9)/5.5,0,1)
        dx=-1100*(1-ease_out(u))
        acc+=cv.warpAffine(img,np.float32([[1,0,dx],[0,1,0]]),(W,H),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    return acc/n

# ---------- the gong is struck on the frame it appears
@lru_cache(None)
def gong_layers(i):
    img,arc=base(i);yl=arc(COLS);cx,cy,r=centre_of_curvature(arc)
    R=np.hypot(XX-cx,YY-cy);ux,uy=(XX-cx)/np.maximum(R,1),(YY-cy)/np.maximum(R,1)
    inside=np.clip((YY-yl[None,:]-6)/40,0,1)            # the rim itself stays on the line
    return img,yl,R,ux,uy,inside
def fx_strike(i,k):
    img,yl,R,ux,uy,inside=gong_layers(i);t,j=tt(i,k)
    amp=14*np.exp(-j/4.5);lam=170.;v=55.
    d=amp*np.sin(2*np.pi*(R-v*j)/lam)*inside
    out=cv.remap(img,(XX+d*ux).astype(np.float32),(YY+d*uy).astype(np.float32),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    f=np.exp(-j/1.4)
    out=out*(1+.9*f)
    out=out+(np.exp(-np.maximum(YY-yl[None,:],0)/22)*(YY>yl[None,:]-3)*1.4*f)[...,None]*np.float32([1,.82,.55])
    sh=np.exp(-j/2.6)
    return about(out,1+.04*sh,.35*sh*np.sin(j*2.6),dx=14*sh*np.sin(j*3.1),dy=9*sh*np.cos(j*2.4))

# ---------- a camera truck along a long subject
def fx_truck(i,k):
    sh=ROWS[i];t,j=tt(i,k);tr=sh['truck'];sec=j/24-(sh['frames']-1)/48
    m=int(abs(tr)*sh['frames']/48)+40
    img,_=base(i,m)
    acc=np.zeros((H,W,3),np.float32)
    for sub in (-.3,0,.3):
        dx=tr*(sec+sub/24)
        acc+=cv.warpAffine(img,np.float32([[1,0,-(m+dx)],[0,1,-m]]),(W,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    return acc/3

# ---------- long-exposure light trails along the bridge deck
CARS=[(-.10,95,10,(1,.93,.80)),(.15,80,10,(1,.93,.80)),(.42,105,10,(1,.93,.80)),(.70,90,10,(1,.93,.80)),
      (1.10,-85,22,(1,.18,.08)),(.86,-100,22,(1,.18,.08)),(.55,-75,22,(1,.18,.08)),(.25,-95,22,(1,.18,.08))]
def fx_trails(i,k):
    img,arc=base(i);t,j=tt(i,k);out=img*.82
    for x0,v,dy,col in CARS:
        xa=x0*W;xb=xa+v*(j+1)
        lo,hi=sorted((xa,xb))
        xs=np.arange(max(lo,-20),min(hi,W+20),3,dtype=np.float32)
        if len(xs)<2:continue
        ys=arc(xs)+dy
        lay=np.zeros((H,W),np.uint8)
        cv.polylines(lay,[np.stack([xs*4,ys*4],1).astype(np.int32)],False,255,3,cv.LINE_AA,shift=2)
        l=lay.astype(np.float32)/255
        head=np.exp(-np.abs(XX-xb)/260)                      # brightest at the car, fading back along the trail
        l=l*(.35+.65*head)
        out=out+(cv.GaussianBlur(l,(0,0),1.2)*1.5+cv.GaussianBlur(l,(0,0),7)*.9)[...,None]*np.float32(col)
    return out

# ---------- the umbrella twirls; the light behind it stays
def fx_umbrella(i,k):
    tex,light,alpha,run,m=v6.umb_split(i);img=v5b.umb_layers(i)[0];sh=ROWS[i];j=k-sh['start']
    acc=np.zeros((H,W,3),np.float32)
    for sub in np.linspace(-.35,.35,5):
        u=(j+sub)/(sh['frames']-1);ang=-14*(.5*u+.5*u*u)
        Rm=cv.getRotationMatrix2D(run,ang,1.)
        rt=cv.warpAffine(tex,Rm,(W+2*m,H+2*m),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
        a=alpha[...,None]
        acc+=(img*(1-a)+rt*light[...,None]*a)[m:m+H,m:m+W]
    return acc/5

# ---------- line drawings grow from the centre outward, like a compass arc
def fx_drawing(i,k):
    blue,lines,grid=v6.drawing_layers(i);sh=ROWS[i];t=(k-sh['start']+1)/max(1,sh['frames']-1)
    reveal=np.clip((ease_out(min(t,1))*1.15*(W/2)-np.abs(XX-W/2))/70,0,1)
    ink=np.float32([.90,.95,1.]);out=blue*(1-grid[...,None])+grid[...,None]*ink
    a=(lines*reveal)[...,None]*.92
    return out*(1-a)+ink*a

v5b.FX.update(still=fx_still,scroll=fx_scroll,polar=fx_polar,crack=fx_crack,stars=fx_stars,heat=fx_heat,earthrise=fx_earthrise,whip=fx_whip,strike=fx_strike,
              truck=fx_truck,trails=fx_trails,umbrella=fx_umbrella,drawing=fx_drawing)
frame=v6.frame

if __name__=='__main__':
    a=sys.argv[1:]
    if '--frames' in a:
        for k in map(int,a[a.index('--frames')+1:]):cv.imwrite(str(ROOT/'study'/f'v7-{k}.png'),cv.cvtColor(to8(frame(k)),cv.COLOR_RGB2BGR))
    elif '--sheet' in a:
        lo,hi=map(int,a[a.index('--sheet')+1:a.index('--sheet')+3]);tiles=[]
        for k in range(lo,hi,2):
            t=cv.resize(to8(frame(k)),(320,180),interpolation=cv.INTER_AREA);cv.putText(t,str(k),(4,14),cv.FONT_HERSHEY_SIMPLEX,.42,(255,255,0),1);tiles.append(t)
        while len(tiles)%8:tiles.append(np.zeros_like(tiles[0]))
        cv.imwrite(str(ROOT/'study'/'v7-sheet.jpg'),cv.cvtColor(np.vstack([np.hstack(tiles[n:n+8]) for n in range(0,len(tiles),8)]),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,82])
    else:
        name=a[a.index('--name')+1] if '--name' in a else 'v7';(ROOT/'out').mkdir(exist_ok=True);path=ROOT/'out'/f'{name}-silent.mp4'
        cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for k in range(START,END):p.stdin.write(to8(frame(k)).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        info=[dict(r,framing=v5b.framing(r)[2] if 'plate' in r else None) for r in ROWS]
        (ROOT/f'timeline-{name}.json').write_text(json.dumps(dict(fps=24,frames=[START,END],line=v5b.lock.LINE,shots=info),ensure_ascii=False,indent=1)+'\n')
