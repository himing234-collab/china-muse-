"""V5b segment renderer: V4 frames 328–477 (13.667–19.875 s).
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v5b.py            # out/v5b-segment-silent.mp4
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v5b.py --stills   # study/v5b-stills.jpg (first/mid/last of every shot)
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v5b.py --frames 378 380 383   # study/v5b-<k>.png
Order per frame: framed plate (lock.py) -> grade -> motion module -> title -> film finish."""
import sys,json,subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np,cv2 as cv
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'china-v4'))
from lettering import _coverage,_SIZE
import lock
from cut_v5b import schedule,START,END
cv.setNumThreads(6)
W,H=1920,1080;CY=lock.LINE*H
LUMA=np.array([.2126,.7152,.0722],np.float32)
XX,YY=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
COLS=np.arange(W,dtype=np.float32)
LOCK=json.loads((ROOT/'lock.json').read_text())
ROWS=schedule()

# ---------- framing and grade
@lru_cache(None)
def raw(name):
    return cv.cvtColor(cv.imread(str(ROOT/'plates'/f'{name}.png')),cv.COLOR_BGR2RGB).astype(np.float32)/255

def framing(sh,margin=0):
    """Affine plate->screen that puts the plate's crest on the shared line, and the screen arc y(x)."""
    name=sh['plate'];a=dict(LOCK[name]['arc']);a['c']+=sh.get('dc',0.)
    pw,ph=LOCK[name]['size'];xv,yv=lock.vertex(a)
    k=a['s']*ph/(pw/2)**2
    X0,Y0=sh.get('xv',.5)*W,CY;px,py=xv*pw,yv*ph
    cover=max(X0/px,(W-X0)/(pw-px),Y0/py,(H-Y0)/(ph-py))*1.004
    s_sag=k*W*W/(4*sh.get('sag',.15)*H) if k>1e-9 else cover
    s=max(cover,min(s_sag,sh.get('smax',1.4)))
    off=(X0-s*px+margin,Y0-s*py+margin)
    M=np.float32([[s,0,off[0]],[0,s,off[1]]])
    def arc(X):
        u=((np.asarray(X,np.float32)+margin-off[0])/s/pw)*2-1
        return s*ph*(a['c']+a['t']*u+a['s']*u*u)+off[1]-margin
    return M,arc,dict(scale=float(s),cover=float(cover),sag=float(k*W*W/(4*s*H)))

def grade(img,soften=True):
    """Common print: soft highlight shoulder, chroma soft-clip, a little less AI micro-contrast."""
    lab=cv.cvtColor(np.ascontiguousarray(img,np.float32),cv.COLOR_RGB2Lab)
    L=lab[...,0]/100;L=np.where(L>.80,.80+.20*np.tanh((L-.80)/.20),L);lab[...,0]=L*100
    C=np.hypot(lab[...,1],lab[...,2]);Cm=86.
    f=np.where(C>1e-3,Cm*np.tanh(C*.97/Cm)/np.maximum(C,1e-3),1.).astype(np.float32)
    lab[...,1]*=f;lab[...,2]*=f
    out=cv.cvtColor(lab,cv.COLOR_Lab2RGB)
    if soften:out=.6*out+.4*cv.GaussianBlur(out,(0,0),.85)
    return np.clip(out,0,1)

@lru_cache(None)
def base(i,margin=0):
    sh=ROWS[i];M,arc,_=framing(sh,margin)
    img=cv.warpAffine(raw(sh['plate']),M,(W+2*margin,H+2*margin),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    if sh.get('flip'):img=img[:,::-1].copy()
    img=grade(img)
    if sh.get('dof'):
        yl=arc(np.arange(-margin,W+margin,dtype=np.float32))
        d=np.clip((yl[None,:]-np.arange(H+2*margin,dtype=np.float32)[:,None]+margin-14)/380,0,1)**.8
        img=img+(cv.GaussianBlur(img,(0,0),sh['dof'])-img)*d[...,None]
    return img,arc

def splat(img,x,y,sigma,color,amp):
    """Add a small gaussian light."""
    r=int(3*sigma)+2;x0,y0=int(x)-r,int(y)-r;x1,y1=int(x)+r+1,int(y)+r+1
    if x1<=0 or y1<=0 or x0>=img.shape[1] or y0>=img.shape[0]:return
    gx=np.exp(-((np.arange(x0,x1)-x)**2)/(2*sigma*sigma));gy=np.exp(-((np.arange(y0,y1)-y)**2)/(2*sigma*sigma))
    g=(gy[:,None]*gx[None,:]*amp).astype(np.float32)
    cx0,cy0=max(0,x0),max(0,y0);cx1,cy1=min(img.shape[1],x1),min(img.shape[0],y1)
    img[cy0:cy1,cx0:cx1]+=g[cy0-y0:cy1-y0,cx0-x0:cx1-x0,None]*np.float32(color)

def points(img,px,py,val,color,blur):
    """Accumulate many tiny lights (sub-pixel bilinear), then soften."""
    acc=np.zeros(img.shape[:2],np.float32)
    ok=(px>=0)&(px<img.shape[1]-1)&(py>=0)&(py<img.shape[0]-1)
    px,py,val=px[ok],py[ok],val[ok];x0=np.floor(px).astype(int);y0=np.floor(py).astype(int);fx=px-x0;fy=py-y0
    for dx,dy,w in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):np.add.at(acc,(y0+dy,x0+dx),val*w)
    if blur:acc=cv.GaussianBlur(acc,(0,0),blur)
    img+=acc[...,None]*np.float32(color)

# ---------- motion modules
def fx_still(i,k):return base(i)[0].copy()

def fx_blender(i,k):
    sh=ROWS[i];j=k-sh['start']
    im=cv.imread(str(ROOT/sh['src']/f'{j+1:03d}.png'),cv.IMREAD_UNCHANGED)
    im=cv.cvtColor(im,cv.COLOR_BGR2RGB).astype(np.float32)/(65535 if im.dtype==np.uint16 else 255)
    return grade(im,soften=False)

BRISTLE=(cv.resize(np.random.default_rng(11).normal(0,1,(1,140)).astype(np.float32),(1,H),interpolation=cv.INTER_LINEAR)[:,0]*26
         +cv.resize(np.random.default_rng(12).normal(0,1,(1,700)).astype(np.float32),(1,H),interpolation=cv.INTER_LINEAR)[:,0]*9)
@lru_cache(None)
def ink_layers(i):
    P1,arc=base(i);yl=arc(COLS);lum=P1@LUMA
    paper=float(np.median(lum[:int(CY*.55)]))
    above=YY<yl[None,:]-6
    spots=((lum<paper-.16)|(P1[...,0]-P1[...,2]>.25))&above
    spots=cv.dilate(spots.astype(np.uint8),np.ones((11,11),np.uint8))
    clean=cv.inpaint((P1*255).astype(np.uint8),spots*255,11,cv.INPAINT_TELEA).astype(np.float32)/255
    dy0=YY-yl[None,:];stroke=(lum<paper-.11)&(dy0>-90)&(dy0<260)
    topy=np.where(stroke.any(0),np.argmax(stroke,0),yl+200).astype(np.float32)
    ym=np.minimum(yl,cv.blur(topy[None,:],(41,1))[0])-10
    mapy=np.clip(np.where(YY>ym[None,:],2*ym[None,:]-YY,YY),0,H-1).astype(np.float32)
    P0=np.where((YY>ym[None,:])[...,None],cv.remap(clean,XX,mapy,cv.INTER_LINEAR),P1)
    dy=YY-yl[None,:]
    Ms=np.clip((paper-.20-lum)/.18,0,1)*((dy>-30)&(dy<320))
    return P1,P0,cv.GaussianBlur(Ms.astype(np.float32),(0,0),1.5),yl

def fx_ink(i,k):
    P1,P0,Ms,yl=ink_layers(i);sh=ROWS[i];n=sh['frames'];out=np.zeros_like(P1)
    dy=YY-yl[None,:]
    for sub in (-.2,0,.2):
        t=np.clip((k-sh['start']+.5+sub)/n,0,1);e=.6*t+.4*t*t*(3-2*t)
        head=.655*W+(1.14-.655)*W*e
        xs=XX+.16*dy+BRISTLE[:,None]
        Rs=np.clip((head-xs)/18,0,1)
        Rw=np.clip((head-130-XX-.32*np.maximum(dy,0))/280,0,1)
        a=Ms*Rs+(1-Ms)*Rw
        wet=Ms*np.clip(1-(head-xs)/120,0,1)*(xs<head)
        out+=(P0+(P1-P0)*a[...,None])*(1-.18*wet)[...,None]
    return out/3

def fx_bridge(i,k):
    img,arc=base(i);img=img.copy();j=k-ROWS[i]['start']
    for x0,v,col,amp in ((.17,2.1,(1,.92,.76),1.),(.36,1.5,(1,.92,.76),.8),(.57,-1.7,(1,.32,.16),.75),(.81,1.9,(1,.92,.76),.9)):
        for sub in np.linspace(-.25,.25,5):
            X=x0*W+v*(j+sub);Y=float(arc(np.float32(X)))+6
            splat(img,X,Y,2.8,col,.95*amp/5);splat(img,X,Y,11,col,.16*amp/5)
    return img

@lru_cache(None)
def drum_layers(i):
    img,arc=base(i);yl=arc(COLS);lum=img@LUMA
    sat=cv.cvtColor(img,cv.COLOR_RGB2HSV)[...,1]
    above=YY<yl[None,:]-5
    # u2net finds sticks and ribbons inside the lit haze; plain thresholds find hands and sleeves on the dark sides
    from rembg import remove,new_session
    top=int(yl.max())+10
    sal=np.asarray(remove((np.clip(img[:top],0,1)*255).astype(np.uint8),session=new_session('u2net'),only_mask=True,post_process_mask=True),np.float32)/255
    m1=np.zeros((H,W),np.float32);m1[:top]=sal
    sides=(XX<.40*W)|(XX>.60*W)
    m2=(((lum>.15)|((sat>.45)&(lum>.07)))&sides)|((lum>.07)&(YY<.30*H)&((XX<.35*W)|(XX>.65*W)))
    fg=(((m1>.5)|m2)&above).astype(np.uint8)
    fg=cv.morphologyEx(fg,cv.MORPH_OPEN,np.ones((5,5),np.uint8))
    n,lab,st,cen=cv.connectedComponentsWithStats(fg,8)
    arms=[]
    for side in (0,1):
        ids=[c for c in range(1,n) if st[c,cv.CC_STAT_AREA]>2500 and ((cen[c][0]<W/2)==(side==0))]
        m=np.isin(lab,ids).astype(np.uint8)
        m=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((21,21),np.uint8))
        ff=np.pad(m,1);cv.floodFill(ff,np.zeros((H+4,W+4),np.uint8),(0,0),1)
        m=(m|(1-ff[1:-1,1:-1]))&above.astype(np.uint8)
        m=cv.dilate(m,np.ones((3,3),np.uint8))
        ys,xs=np.nonzero(m)
        low=ys>arc(xs.astype(np.float32))-160
        ti=np.argmin(np.where(low,np.abs(xs-W/2),1e9));tip=(float(xs[ti]),float(ys[ti]))
        topx=xs[ys<20];xe=float(topx.mean()) if topx.size else (W*.12 if side==0 else W*.88)
        piv=(xe-150 if side==0 else xe+150,-420.)
        al=cv.GaussianBlur(m.astype(np.float32),(0,0),1.3)
        near=(YY>arc(XX)-170).astype(np.float32)
        al*=1-near*(1-np.clip((lum-.06)/.06,0,1))
        arms.append(dict(alpha=al,tip=tip,piv=piv))
    hole=cv.dilate(((arms[0]['alpha']+arms[1]['alpha'])>.02).astype(np.uint8),np.ones((15,15),np.uint8))*(YY<yl[None,:]-3).astype(np.uint8)
    small=cv.resize((img*255).astype(np.uint8),(W//2,H//2),interpolation=cv.INTER_AREA)
    fill=cv.inpaint(small,cv.resize(hole,(W//2,H//2),interpolation=cv.INTER_NEAREST)*255,7,cv.INPAINT_TELEA)
    fill=cv.resize(fill,(W,H),interpolation=cv.INTER_CUBIC).astype(np.float32)/255
    bg=np.where(hole[...,None]>0,fill,img)
    # difference matte: inside the cut-out, only pixels that differ from the filled background travel with the arm
    diff=np.abs(img-bg).max(axis=2)
    dm=cv.GaussianBlur(np.clip((diff-.035)/.07,0,1),(0,0),1.)
    band=((YY>yl[None,:]-34)&(YY<yl[None,:])).astype(np.float32)
    keep=1-band*(1-np.clip((lum-.17)/.06,0,1))          # the drumhead's dark far edge stays on the drum
    for a in arms:
        a['alpha']=a['alpha']*dm*keep
        tx,ty=a['tip'];target=float(arc(np.float32(tx)))+38
        best=min(np.arange(-15,15,.05),key=lambda d:abs((cv.getRotationMatrix2D(a['piv'],float(d),1.)@np.array([tx,ty,1]))[1]-target)
                 if (cv.getRotationMatrix2D(a['piv'],float(d),1.)@np.array([tx,ty,1]))[1]>ty-1 else 1e9)
        a['hit']=float(best);a['rgb']=img*a['alpha'][...,None]
    return bg,arms,yl

KEYS=((-.5,10.),(.3,0.),(1.1,1.),(3.8,8.),(8.,6.),(11.,4.5))   # contact 12 ms after the 15.75 s hit   # degrees from the contact pose, by frame
def drum_angle(j):
    xs,vs=zip(*KEYS);return float(np.interp(j,xs,vs))

@lru_cache(None)
def dust(i):
    _,arms,yl=drum_layers(i);rng=np.random.default_rng(7);parts=[]
    for a in arms:
        M=cv.getRotationMatrix2D(a['piv'],a['hit'],1.);x,y=M@np.array([*a['tip'],1])
        n=1500;ang=rng.normal(0,.8,n);sp=rng.uniform(2.5,17,n)
        parts.append(dict(x=x+rng.normal(0,14,n),y=y-6+rng.normal(0,4,n),vx=np.sin(ang)*sp,vy=-np.abs(np.cos(ang))*sp,
                          life=rng.uniform(5,14,n),val=rng.uniform(.16,.70,n),cx=x,cy=y))
    return parts

def fx_drum(i,k):
    bg,arms,yl=drum_layers(i);j=k-ROWS[i]['start']
    out=np.zeros_like(bg)
    subs=np.linspace(-.25,.25,13 if j<2.5 else 5)
    for sub in subs:
        fr=bg.copy()
        for a in arms:
            # drum_angle is "how far above the contact pose"; which rotation sense lifts the tip depends on the side
            M=cv.getRotationMatrix2D(a['piv'],a['hit']-np.sign(a['hit'])*drum_angle(j+sub),1.)
            al=cv.warpAffine(a['alpha'],M,(W,H),flags=cv.INTER_LINEAR)
            rgb=cv.warpAffine(a['rgb'],M,(W,H),flags=cv.INTER_LINEAR)
            fr=fr*(1-al[...,None])+rgb
        out+=fr/len(subs)
    T0=.3
    if j+.25>T0:
        for p in dust(i):
            for sub in np.linspace(-.25,.25,4):
                tt=j+sub-T0
                if tt<=0:continue
                dr=(1-.86**tt)/(1-.86);x=p['x']+p['vx']*dr;y=p['y']+p['vy']*dr+.10*tt*tt
                v=p['val']*np.clip(1-tt/p['life'],0,1)*np.clip(tt*2,0,1)/4
                points(out,x,y,v,(1,.9,.74),.9)
            for s in range(3):
                tt=j-T0;r=22+18*tt;amp=.05*np.exp(-tt/4.5)*(tt>0)
                splat(out,p['cx']+(s-1)*26,p['cy']-8-6*tt-8*s,r,(1,.88,.72),amp)
    if j>T0:
        dyv=3.5*np.exp(-(j-T0)/1.3)*np.cos(2*np.pi*(j-T0)/2.8)
        out=cv.warpAffine(out,np.float32([[1,0,0],[0,1,dyv]]),(W,H),borderMode=cv.BORDER_REFLECT)
    return out

@lru_cache(None)
def umb_layers(i):
    m=260;img,arc=base(i,margin=m)
    yl=arc(np.arange(-m,W+m,dtype=np.float32))
    gy=np.arange(H+2*m,dtype=np.float32)[:,None]
    alpha=cv.GaussianBlur((gy>yl[None,:]-m+1.0).astype(np.float32),(0,0),1.1)
    # ribs converge on the runner below the frame: intersect the rib lines
    g=cv.cvtColor((img*255).astype(np.uint8),cv.COLOR_RGB2GRAY)
    e=cv.Canny(cv.GaussianBlur(g,(0,0),1.5),30,90)*(alpha>.5)
    L=cv.HoughLinesP(e.astype(np.uint8),1,np.pi/360,80,minLineLength=140,maxLineGap=12)
    A=[];b=[]
    for x1,y1,x2,y2 in (L.reshape(-1,4) if L is not None else []):
        if abs(x2-x1)<1e-3 and abs(y2-y1)<1e-3:continue
        nx,ny=y2-y1,-(x2-x1);nn=np.hypot(nx,ny);nx/=nn;ny/=nn
        if abs(ny)>.97:continue                      # nearly horizontal: rim, not a rib
        A.append((nx,ny));b.append(nx*x1+ny*y1)
    A=np.array(A);b=np.array(b);r=np.linalg.lstsq(A,b,rcond=None)[0]
    for _ in range(4):
        res=np.abs(A@r-b);keep=res<max(6,np.percentile(res,60));r=np.linalg.lstsq(A[keep],b[keep],rcond=None)[0]
    return img,alpha,(float(r[0]),float(r[1])),m

def fx_umbrella(i,k):
    img,alpha,run,m=umb_layers(i);sh=ROWS[i];j=k-sh['start']
    acc=np.zeros((H,W,3),np.float32)
    for sub in (-.2,0,.2):
        R=cv.getRotationMatrix2D(run,-3.4*(j+sub)/(sh['frames']-1),1.)
        rot=cv.warpAffine(img,R,(W+2*m,H+2*m),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
        acc+=(img*(1-alpha[...,None])+rot*alpha[...,None])[m:m+H,m:m+W]
    return acc/3

@lru_cache(None)
def tiehua_layers(i):
    img,arc=base(i);yl=arc(COLS);lum=img@LUMA
    xc=W*ROWS[i].get('xv',.5);yc=float(arc(np.float32(xc)))
    gy=np.clip(YY/CY,0,1)[...,None]
    sky=np.float32([.016,.022,.050])*(1-gy**1.7)+np.float32([.085,.050,.034])*gy**1.7
    frame_=(np.abs(XX-xc)<75)&(YY>yc-80)&(YY<yl[None,:]+3)&(lum<.30)
    above=(YY<yl[None,:]-1.5)&~frame_
    a=cv.GaussianBlur(above.astype(np.float32),(0,0),1.)[...,None]
    clean=img*(1-a)+sky*a
    rim=((YY>=yl[None,:]-2)&(YY<yl[None,:]+14)).astype(np.float32)
    clean=clean*(1-.55*cv.GaussianBlur(rim,(0,0),2)[...,None])
    # cool the hill's lit edge a little: the burst re-lights it
    return clean,xc,yc,yl

@lru_cache(None)
def sparks(i):
    _,xc,yc,_=tiehua_layers(i);rng=np.random.default_rng(3);S=[]
    for t0,n,spd in ((0.,2600,1.),(7.6,1200,.8)):
        b=t0+rng.uniform(0,2.4,n)**1.5
        ang=np.clip(rng.normal(0,.58,n),-1.4,1.4)
        sp=rng.uniform(40,175,n)*spd*(1+.25*np.abs(ang))
        S.append(dict(b=b,x=xc+rng.normal(0,5,n),y=yc-34+rng.normal(0,4,n),vx=np.sin(ang)*sp,vy=-np.cos(ang)*sp,
                      life=rng.uniform(7,17,n),heat=rng.uniform(.75,1.,n),w=rng.uniform(.5,1.,n)))
    return S
def spark_pos(s,t):
    tt=np.maximum(t-s['b'],0);dr=(1-.87**tt)/(1-.87)
    return s['x']+s['vx']*dr,s['y']+s['vy']*dr+3.2*tt*tt,tt

def fx_tiehua(i,k):
    clean,xc,yc,yl=tiehua_layers(i);j=k-ROWS[i]['start'];out=clean.copy()
    layers=[np.zeros((H,W),np.uint8) for _ in range(3)]
    for s in sparks(i):
        for sub in np.linspace(-.25,.25,3):
            t=j+sub;x1,y1,tt=spark_pos(s,t);x0,y0,_=spark_pos(s,t-.5)
            live=(tt>0)&(tt<s['life'])
            fade=np.clip(1-tt/s['life'],0,1)**.7;heat=s['heat']*np.clip(1-tt/(s['life']*.9),0,1)
            band=np.digitize(heat,(.35,.7))
            near=np.clip(np.hypot(x1-s['x'],y1-s['y'])/160,.35,1)
            for idx in np.nonzero(live)[0]:
                v=int(120*fade[idx]*s['w'][idx]*near[idx])
                if v<6:continue
                cv.line(layers[band[idx]],(int(x0[idx]*4),int(y0[idx]*4)),(int(x1[idx]*4),int(y1[idx]*4)),v,1,cv.LINE_AA,shift=2)
    cols=((.95,.22,.05),(1.,.55,.16),(1.,.86,.55))
    glow=np.zeros_like(out)
    for L,c in zip(layers,cols):
        f=L.astype(np.float32)/255*1.6
        out+=f[...,None]*np.float32(c);glow+=f[...,None]*np.float32(c)
    out+=cv.GaussianBlur(glow,(0,0),5)*.65+cv.GaussianBlur(glow,(0,0),24)*.45
    burst=np.exp(-max(j,0)/5.)+.55*np.exp(-max(j-7.6,0)/4.)*(j>7.6)
    splat(out,xc,yc-10,60,(1,.45,.12),.18*burst+.05);splat(out,xc,yc-12,8,(1,.85,.6),.35*burst+.06)
    return out

@lru_cache(None)
def embers(i):
    rng=np.random.default_rng(5);n=60;_,arc=base(i)
    x=rng.uniform(0,W,n);y=np.array([rng.uniform(.06,.95)*float(arc(np.float32(xx))) for xx in x])
    return dict(x=x,y=y,vx=rng.normal(.6,.8,n),vy=-rng.uniform(1.5,4.5,n),a=rng.uniform(.2,.9,n),ph=rng.uniform(0,6,n),s=rng.uniform(1.,2.,n))
def fx_embers(i,k):
    img,_=base(i);img=img.copy();e=embers(i);j=k-ROWS[i]['start']
    for n in range(len(e['x'])):
        fl=.65+.35*np.sin(e['ph'][n]+j*1.7)
        for sub in (-.2,0,.2):
            x=e['x'][n]+e['vx'][n]*(j+sub);y=e['y'][n]+e['vy'][n]*(j+sub)
            splat(img,x,y,e['s'][n],(1,.55,.18),.55*e['a'][n]*fl/3);splat(img,x,y,5,(1,.45,.12),.06*e['a'][n]*fl/3)
    return img

@lru_cache(None)
def steam_layers(i):
    img,arc=base(i);yl=arc(COLS);lum=img@LUMA
    bgl=cv.GaussianBlur(cv.erode(lum,np.ones((31,31),np.uint8)),(0,0),18)
    above=(YY<yl[None,:]-4).astype(np.float32)
    a=np.clip((lum-bgl-.03)/.22,0,1)*cv.GaussianBlur(above,(0,0),6)
    bgc=cv.GaussianBlur(cv.erode(img,np.ones((31,31),np.uint8)),(0,0),18)
    plain=img+(bgc-img)*a[...,None]
    col=np.float32([.78,.81,.80])
    rng=np.random.default_rng(9);nz=[cv.resize(rng.normal(0,1,(9,16)).astype(np.float32),(W,H),interpolation=cv.INTER_CUBIC) for _ in range(4)]
    return plain,a,col,nz,above
def fx_steam(i,k):
    plain,a,col,nz,above=steam_layers(i);j=k-ROWS[i]['start']
    dx=7*(nz[0]*np.cos(j*.35)+nz[1]*np.sin(j*.35))+.8*j;dy=2.6*j+5*(nz[2]*np.cos(j*.3)+nz[3]*np.sin(j*.3))
    at=cv.remap(a,(XX-dx).astype(np.float32),(YY+dy).astype(np.float32),cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)*above
    return plain+(col-plain)*at[...,None]*.92

@lru_cache(None)
def orbit_layers(i):
    img,arc=base(i);lum=img@LUMA
    m=((lum>.06)&(YY<CY-90)).astype(np.uint8)
    m=cv.dilate(m,np.ones((7,7),np.uint8)).astype(np.float32)
    space=np.float32(np.median(img[(YY<CY-120)&(m<.5)],axis=0))
    return img*(1-m[...,None])+space*m[...,None],img*m[...,None],m
def fx_orbit(i,k):
    plain,stn,m=orbit_layers(i);j=k-ROWS[i]['start'];T=np.float32([[1,0,1.7*j],[0,1,-.35*j]])
    mm=cv.warpAffine(m,T,(W,H));return plain*(1-mm[...,None])+cv.warpAffine(stn,T,(W,H))

FX=dict(still=fx_still,blender=fx_blender,ink=fx_ink,bridge=fx_bridge,drum=fx_drum,umbrella=fx_umbrella,
        tiehua=fx_tiehua,embers=fx_embers,steam=fx_steam,orbit=fx_orbit)

# ---------- title: one fixed track above the line (V4 font, sizes and bend), ink chosen once per shot
TITLES=(('more to',328,378),('discover',378,477))
SAG576=.14*H*(576/960)**2
def word(k):
    for text,a,b in TITLES:
        if a<=k<b:
            p=(k-a)/(b-a-1);s0,s1,aspect=_SIZE[text];w=round(s0+(s1-s0)*p);h=round(w*aspect)
            u=(np.arange(w)-(w-1)/2)/576;edge=(w-1)/1152
            bend=float(np.clip(.48*SAG576*edge**2,-.012*w,.017*w))
            mask,pad=_coverage(text,w,h,bend*(u/edge)**2)
            x=(W-w)//2;y=int(np.clip(round(CY-13-.012*w)-h-pad,0,H-mask.height))
            return x,y,np.asarray(mask,np.float32)/255
@lru_cache(None)
def ink(i):
    if ROWS[i].get('ink')=='light':return np.float32([249,245,235])/255,.93
    k=ROWS[i]['start'];x,y,cov=word(k);paper=FX[ROWS[i]['kind']](i,k)[y:y+cov.shape[0],x:x+cov.shape[1]]*255
    core=paper[cov>.75];amb=np.median(core,0);lo,hi=np.percentile(core@LUMA,[25,75])
    if 236-hi>lo-12:
        pig=np.clip(np.float32([249,245,235])+.16*(amb-amb@LUMA),0,255)
        red=max(0.,amb[0]-max(amb[1],amb[2]));op=.92-.12*min(1.,(amb@LUMA)/110)-.18*min(1.,red/140)
    else:pig=.96*np.float32([8,8,10])+.04*amb;op=.90
    return np.float32(pig)/255,float(op)
def title(img,i,k):
    x,y,cov=word(k);pig,op=ink(i)
    sh=ROWS[i].get('shade',0)
    if sh:
        pad=60;m=np.zeros((cov.shape[0]+2*pad,cov.shape[1]+2*pad),np.float32);m[pad:-pad,pad:-pad]=cov
        m=np.clip(cv.GaussianBlur(cv.dilate(m,np.ones((15,15),np.uint8)),(0,0),16)*1.6,0,1)*sh
        y0,x0=y-pad,x-pad;ys,xs_=max(0,y0),max(0,x0);ye,xe=min(H,y0+m.shape[0]),min(W,x0+m.shape[1])
        sub=m[ys-y0:ye-y0,xs_-x0:xe-x0][...,None]
        img[ys:ye,xs_:xe]=img[ys:ye,xs_:xe]*(1-sub) if pig.mean()>.5 else img[ys:ye,xs_:xe]+(1-img[ys:ye,xs_:xe])*sub*.8
    reg=img[y:y+cov.shape[0],x:x+cov.shape[1]]
    img[y:y+cov.shape[0],x:x+cov.shape[1]]=reg+(op*cov)[...,None]*(pig-reg);return img

# ---------- film finish shared by every shot
VIG=(1-.15*((((XX-W/2)/(W/2))**2*.55+((YY-H/2)/(H/2))**2*.45))**1.15).astype(np.float32)[...,None]
def finish(img,k):
    lum=img@LUMA;hi=np.clip((lum-.78)/.22,0,1)[...,None]*img
    img=img+cv.GaussianBlur(hi,(0,0),18)*np.float32([1,.6,.4])*.2
    img=img*VIG
    g=cv.GaussianBlur(np.random.default_rng(k).standard_normal((H,W),dtype=np.float32),(0,0),.7)
    lum=img@LUMA
    return np.clip(img+(g*(.030*(.3+1.6*lum*(1-lum))))[...,None],0,1)

def shot_of(k):return next(i for i,r in enumerate(ROWS) if r['start']<=k<r['end'])
def frame(k,titles=True):
    i=shot_of(k);img=FX[ROWS[i]['kind']](i,k)
    if titles:img=title(img,i,k)
    return finish(img,k)
def to8(img):return (np.clip(img,0,1)*255+.5).astype(np.uint8)

if __name__=='__main__':
    a=sys.argv[1:]
    if '--frames' in a:
        for k in map(int,a[a.index('--frames')+1:]):cv.imwrite(str(ROOT/'study'/f'v5b-{k}.png'),cv.cvtColor(to8(frame(k)),cv.COLOR_RGB2BGR))
    elif '--stills' in a:
        tiles=[]
        for r in ROWS:
            for k in (r['start'],(r['start']+r['end']-1)//2,r['end']-1):
                t=cv.resize(to8(frame(k)),(384,216),interpolation=cv.INTER_AREA)
                cv.putText(t,f"{k} {r.get('plate',r['kind'])}",(4,14),cv.FONT_HERSHEY_SIMPLEX,.42,(255,255,0),1)
                tiles.append(t)
        rows=[np.hstack(tiles[n:n+6]) for n in range(0,len(tiles)-len(tiles)%6,6)]
        if len(tiles)%6:rows.append(np.hstack(tiles[-(len(tiles)%6):]+[np.zeros_like(tiles[0])]*(6-len(tiles)%6)))
        cv.imwrite(str(ROOT/'study'/'v5b-stills.jpg'),cv.cvtColor(np.vstack(rows),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,86])
    else:
        (ROOT/'out').mkdir(exist_ok=True);path=ROOT/'out'/'v5b-segment-silent.mp4'
        cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for k in range(START,END):
            p.stdin.write(to8(frame(k)).tobytes())
            if k in [r['start'] for r in ROWS]:print(k,ROWS[shot_of(k)].get('plate',ROWS[shot_of(k)]['kind']),flush=True)
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        info=[dict(r,framing=framing(r)[2] if 'plate' in r else None) for r in ROWS]
        (ROOT/'timeline-v5b.json').write_text(json.dumps(dict(fps=24,replaces_v4_frames=[START,END],replaces_v4_seconds=[round(START/24,3),round(END/24,3)],line=lock.LINE,shots=info),ensure_ascii=False,indent=1)+'\n')
