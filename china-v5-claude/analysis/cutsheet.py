"""Contact sheets of every cut: last frame of A | first frame of B | 50/50 blend. Cyan/magenta = detected arc of A/B,
yellow tick = 50.5% line, dots = attention point (spectral-residual saliency, plus local motion).
python3 cutsheet.py <film> [rows per sheet]  ->  cuts-<film>-N.jpg"""
import json,sys
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image,ImageDraw,ImageFont
import cuts as C
HERE=Path(__file__).resolve().parent
FONT=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',17)
TW,TH=400,225
def curve(dr,a,col,ox):
    u=np.linspace(-1,1,60);y=(a['crest']+a['tilt']*u+a['sag']*u*u)*TH;x=(u+1)/2*TW+ox
    dr.line(list(zip(x.tolist(),y.tolist())),fill=col,width=2)
def main():
    name=sys.argv[1];per=int(sys.argv[2]) if len(sys.argv)>2 else 9
    F=C.films()[name];fr=C.load(F['path']);M=json.load(open(HERE/'cuts.json'))[name]['cuts']
    rows=[]
    for c in M:
        k=c['frame'];A=fr[k-1];B=fr[k]
        a=C.arc(A);b=C.arc(B)
        tiles=[cv.resize(x,(TW,TH),interpolation=cv.INTER_AREA) for x in (A,B)]
        bl=cv.addWeighted(tiles[0],.5,tiles[1],.5,0)
        im=Image.fromarray(np.hstack(tiles+[bl])[...,::-1]);dr=ImageDraw.Draw(im)
        for ox in (0,TW,2*TW):dr.line((ox,.505*TH,ox+14,.505*TH),fill=(255,220,0),width=3)
        curve(dr,a,(0,230,255),0);curve(dr,b,(255,60,220),TW);curve(dr,a,(0,230,255),2*TW);curve(dr,b,(255,60,220),2*TW)
        for (x,y),ox,col in ((c['attA'],0,(0,230,255)),(c['attB'],TW,(255,60,220)),(c['attA'],2*TW,(0,230,255)),(c['attB'],2*TW,(255,60,220))):
            dr.ellipse((ox+x*TW-7,y*TH-7,ox+x*TW+7,y*TH+7),outline=col,width=3)
        lab=Image.new('RGB',(3*TW,26),(20,20,22));d2=ImageDraw.Draw(lab)
        d2.text((6,3),f"{k}  {c['t']:.2f}s  {c['a']} → {c['b']}   弧顶 {c['crestA']*100:.0f}→{c['crestB']*100:.0f}%  上半L {c['L_up'][0]:.0f}→{c['L_up'][1]:.0f}  下半L {c['L_dn'][0]:.0f}→{c['L_dn'][1]:.0f}  边线重合 {c['edge']:.2f}  起音 {c['onset_ms']:.0f}ms",font=FONT,fill=(230,230,230))
        rows.append(np.vstack([np.asarray(lab),np.asarray(im)]))
    for i in range(0,len(rows),per):
        sheet=np.vstack(rows[i:i+per]);out=HERE/f'cuts-{name}-{i//per+1}.jpg'
        Image.fromarray(sheet).save(out,quality=82);print(out)
if __name__=='__main__':main()
