"""Find each plate's arc and solve the framing that puts every crest on the same line.
python3 lock.py  -> lock.json + study/lock.jpg (yellow: detected arc, cyan: target line after framing)
Plate arcs are fitted as y = c + t*u + s*u^2 with u in [-1, 1] across the plate width (fractions of plate height)."""
import json
from pathlib import Path
import numpy as np,cv2 as cv
ROOT=Path(__file__).resolve().parent
W,H=1920,1080
LINE=.505          # crest height on screen, fraction of H (Opus median .504)
AW,AH=960,540      # analysis size
U=np.linspace(-.97,.97,97);COLS=np.rint((U+1)/2*(AW-1)).astype(int)
# search windows (crest range as fraction of plate height, sag range) where the strongest edge is not the line
HINT={'go':((.38,.50),(.02,.30)),'drum':((.38,.48),(.0,.25)),'opera':((.44,.54),(.05,.45)),'robe2':((.42,.62),(.0,.35)),
      'dunhuang2':((.42,.55),(.05,.45)),'dragon2':((.36,.52),(-.05,.35)),'panda2':((.40,.60),(.05,.45)),'xiaolongbao':((.38,.60),(.0,.40)),
      'bamboo':((.40,.66),(.0,.35)),'greatwall':((.50,.66),(.0,.40)),'cablebridge':((.50,.62),(-.02,.2)),'ink':((.30,.50),(.0,.40)),
      'tiehua':((.52,.66),(.0,.35)),'umbrella':((.38,.52),(.0,.4)),'celadon2':((.36,.52),(.02,.4)),'tiangong_centred':((.45,.58),(.0,.3)),
      'lantern':((.38,.52),(.0,.4)),'greatwall2':((.40,.66),(.0,.40)),'greatwall3':((.44,.62),(.0,.40)),'plates6/s05_tea':((.40,.56),(.0,.30)),'plates7/horse':((.40,.70),(.0,.45)),'plates6/s05b_tea':((.36,.62),(.0,.45)),'plates6/s11_rubbing':((.38,.49),(.05,.5)),'plates6/s17_armillary':((.38,.52),(.05,.5)),'plates6/drum3':((.36,.50),(.0,.3)),'drum2':((.30,.62),(.0,.30)),'plates9/qianli_real':((.40,.52),(-.02,.25)),'plates9/qianli_dome':((.38,.47),(.0,.30)),'plates9/tr4_d':((.40,.52),(.02,.40)),'plates9/go_a':((.36,.54),(.05,.6)),'plates9/go_b':((.36,.54),(.05,.6)),'plates9/go_c':((.36,.54),(.05,.6)),'plates9/go_d':((.36,.54),(.05,.6)),'plates9/jade4_a':((.28,.46),(.05,.45)),'plates9/jade4_b':((.28,.46),(.05,.45)),'plates9/ind_a':((.22,.42),(.05,.55)),'plates9/ind_c':((.22,.42),(.05,.55)),'plates9/jade4_b_framed':((.44,.56),(.05,.45)),'plates9/ind_a_framed':((.44,.56),(.05,.55)),'plates9/go3_d':((.34,.46),(.02,.45)),'plates9/ind2_d':((.28,.44),(.05,.6)),'plates9/ind2_d_framed':((.44,.56),(.05,.6)),'plates9/luo_b':((.40,.48),(.05,.5)),'plates9/type_c':((.44,.53),(.02,.4)),'plates9/type_d':((.46,.56),(.02,.4))}
# Muse 版底图 HINT（2026-12-10，probe_lock.py 实测选窗；原仓库 AGENTS.md 步骤 4 允许；s04_kiln、s15_fan 是补出后的新图；ind2_d 是方案 A 留档；cablebridge 是夜景大桥的远处灯带；ind2_zharan 是镜 5 选定的扎染布）
# 2026-12-11 重做后的两张：s01_wall_moon 是长城弧顶（月亮正后方、弧顶约 48.7% 高）；cablebridge 是斜拉桥桥面的灯带（弧顶约 53.4% 高、居中）。夜景车灯版的窗口 (.53,.60),(-.05,.05) 已作废。
HINT.update({'plates6/s01_wall_moon':((.36,.58),(-.04,.20)),'plates6/s04_kiln':((.25,.75),(.00,.50)),'plates9/ind2_d':((.25,.50),(.05,.50)),'cablebridge':((.40,.60),(-.02,.12)),'plates9/ind2_zharan':((.25,.75),(.00,.50)),'plates9/hs3_i':((.25,.50),(-.02,.30)),'plates6/s12_lacquer':((.00,.30),(-.02,.50)),'plates6/s15_fan':((.05,.85),(-.05,.60)),'thermal':((.20,.50),(.05,.50))})
def detect(img,crest=(.15,.85),sag=(-.05,.6)):
    b=cv.GaussianBlur(cv.resize(img,(AW,AH),interpolation=cv.INTER_AREA),(0,0),2.2).astype(np.float32)/255
    lab=cv.cvtColor(b,cv.COLOR_RGB2Lab);lab[...,0]*=1.0
    g=np.linalg.norm(lab[4:]-lab[:-4],axis=2);g=np.pad(g,((2,2),(0,0)))[:,COLS]
    g=g/np.maximum(np.percentile(g,99.5,axis=0,keepdims=True),3)
    C=np.arange(int(crest[0]*AH),int(crest[1]*AH));S=np.arange(int(sag[0]*AH),int(sag[1]*AH),2);T=np.arange(-50,51,5)
    best=None
    for c0 in range(0,len(C),40):
        cc=C[c0:c0+40]
        Y=cc[:,None,None,None]+T[None,None,:,None]*U+S[None,:,None,None]*U**2
        Yi=np.clip(np.rint(Y).astype(int),0,AH-1);ok=(Y>=0)&(Y<AH)
        sc=(np.minimum(g[Yi,np.arange(len(COLS))],1.2)*ok).mean(-1)-.0004*np.abs(T)[None,None,:]
        i=np.unravel_index(np.argmax(sc),sc.shape)
        if best is None or sc[i]>best[0]:best=(sc[i],cc[i[0]],S[i[1]],T[i[2]])
    sc,c,s,t=best
    # refine: per-column subpixel peak near the coarse curve, robust parabola fit
    yy=c+t*U+s*U**2;pts=[]
    for j,(x,y0) in enumerate(zip(COLS,yy)):
        lo,hi=int(max(0,y0-6)),int(min(AH-1,y0+6));col=g[lo:hi+1,j]
        if col.size<3 or col.max()<.35:continue
        k=int(np.argmax(col));pts.append((U[j],lo+k,col[k]))
    p=np.array(pts)
    for _ in range(3):
        A=np.stack([np.ones(len(p)),p[:,0],p[:,0]**2],1);wts=p[:,2]
        coef,*_=np.linalg.lstsq(A*wts[:,None],p[:,1]*wts,rcond=None)
        r=np.abs(A@coef-p[:,1]);keep=r<max(1.5,np.percentile(r,80));p=p[keep]
    c,t,s=coef/AH
    return dict(c=float(c),t=float(t),s=float(s),score=float(sc),n=int(len(p)))
def vertex(a):
    u=np.clip(-a['t']/(2*a['s']),-1,1) if a['s']>1e-4 else 0.
    return float((u+1)/2),float(a['c']+a['t']*u+a['s']*u*u)
def solve(a,pw,ph,sag_target,xv_target=.5,smin=None):
    """Scale and offset (screen px = s*plate px + off) so the vertex lands on (xv_target*W, LINE*H)."""
    xv,yv=vertex(a)
    k=a['s']*ph/(pw/2)**2                       # plate px^-1
    s_sag=k*W*W/(4*sag_target*H)
    X0,Y0=xv_target*W,LINE*H;px,py=xv*pw,yv*ph
    cover=max(X0/px,(W-X0)/(pw-px),Y0/py,(H-Y0)/(ph-py))
    s=max(s_sag,cover*1.003,smin or 0)
    return dict(scale=float(s),off=(float(X0-s*px),float(Y0-s*py)),sag_screen=float(k*W*W/(4*s*H)),cover=float(cover),vertex=(xv,yv))
if __name__=='__main__':
    import sys
    names=sys.argv[1:] or list(HINT)
    old=json.loads((ROOT/'lock.json').read_text()) if (ROOT/'lock.json').exists() else {}
    tiles=[]
    for n in names:
        im=cv.cvtColor(cv.imread(str(ROOT/(n+'.png') if '/' in n else ROOT/'plates'/f'{n}.png')),cv.COLOR_BGR2RGB);ph,pw=im.shape[:2]
        cr,sg=HINT.get(n,((.36,.66),(-.02,.5)) if n.startswith(('plates6/','plates7/','plates9/')) else ((.15,.85),(-.05,.6)))
        a=detect(im,cr,sg);old[n]=dict(arc=a,size=(pw,ph))
        t=cv.resize(im,(640,360));u=np.linspace(-1,1,640);y=(a['c']+a['t']*u+a['s']*u*u)*360
        cv.polylines(t,[np.stack([np.arange(640),y],1).astype(np.int32)],False,(255,230,0),2,cv.LINE_AA)
        xv,yv=vertex(a);cv.circle(t,(int(xv*640),int(yv*360)),5,(255,0,255),-1)
        cv.putText(t,f"{n.split('/')[-1]} v({xv:.2f},{yv:.3f}) sag{a['s']:.3f} n{a['n']}",(6,20),cv.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),2)
        tiles.append(t)
    (ROOT/'lock.json').write_text(json.dumps(old,indent=1))
    rows=[np.hstack(tiles[i:i+4]+[np.zeros((360,640,3),np.uint8)]*(4-len(tiles[i:i+4]))) for i in range(0,len(tiles),4)]
    cv.imwrite(str(ROOT/'study'/'lock.jpg'),cv.cvtColor(np.vstack(rows),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,85])
