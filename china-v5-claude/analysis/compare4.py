"""Opus / Fable / V5b / V6 stacked, each with a motion strip (orange = something moves inside the shot, grey = still,
white ticks = cuts, red = playhead). All start at 0 s and play at their own speed; output 24 fps, 24 s.
python3 compare4.py [rows...] -> ../out/China-4way-motion.mp4 (silent; ../export adds the V6 score)"""
import json,sys,subprocess
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;WORK=HERE.parent.parent
M=json.loads((HERE/'motion.json').read_text())
FONT=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',24)
SMALL=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',15)
ROWS=[('opus','Opus 原片',WORK/'china-reference/opus.mp4'),('fable','Fable 原片',WORK/'china-reference/fable.mp4'),
      ('v5b','V5b',WORK/'china-v5-claude/out/China-V5b-claude-full.mp4'),('v6','V6',WORK/'china-v5-claude/out/China-V6-claude.mp4'),
      ('v61','V6.1',WORK/'china-v5-claude/out/China-V61-claude.mp4'),('v7','V7',WORK/'china-v5-claude/out/China-V7-claude.mp4'),
      ('v71','V7.1',WORK/'china-v5-claude/out/China-V71-claude.mp4')]
sel=[a for a in sys.argv[1:] if not a.startswith('--')]
ROWS=[r for r in ROWS if r[0] in sel] if sel else ROWS[:4]
NAME=sys.argv[sys.argv.index('--out')+1] if '--out' in sys.argv else 'China-4way-motion'
VW,VH,SH=960,540,46;PX=40   # strip: 40 px per second
def frames(path):
    cap=cv.VideoCapture(str(path));out=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        out.append(cv.resize(f,(VW,VH),interpolation=cv.INTER_AREA))
    return out
def strip(d):
    fps=d['fps'];n=d['n'];im=Image.new('RGB',(VW,SH),(18,18,20));dr=ImageDraw.Draw(im)
    cam=np.array(d['camera']);loc=np.array(d['local']);mv=np.array(d['moving'])
    for k in range(n):
        x0=k/fps*PX;x1=(k+1)/fps*PX
        if mv[k]:
            amt=min(1,max(np.log1p(cam[k])/np.log1p(30),loc[k]/.6))
            h=6+int(30*amt);dr.rectangle((x0,SH-4-h,x1,SH-4),fill=(240,140,40))
        else:dr.rectangle((x0,SH-6,x1,SH-4),fill=(110,110,115))
    for c in d['cuts']:x=c/fps*PX;dr.line((x,4,x,SH-2),fill=(235,235,235))
    for s in range(0,25,2):dr.text((s*PX+2,2),f'{s}s',font=SMALL,fill=(130,130,135))
    return np.asarray(im)[...,::-1].copy()
def main():
    data=[(key,label,frames(path),M[key]) for key,label,path in ROWS]
    strips={key:strip(d) for key,_,_,d in data}
    out=WORK/'china-v5-claude/out'/f'{NAME}-silent.mp4'
    H=(VH+SH)*len(data)
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{VW}x{H}','-framerate','24','-i','pipe:0',
         '-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for k in range(576):
        t=k/24;rows=[]
        for key,label,fr,d in data:
            j=int(round(t*d['fps']))
            if j<len(fr):img=fr[j].copy();moving=d['moving'][min(j,len(d['moving'])-1)];ended=False
            else:img=(fr[-1]*.35).astype(np.uint8);moving=False;ended=True
            pil=Image.fromarray(img[...,::-1].copy());dr=ImageDraw.Draw(pil)
            tag=label+('（已结束）' if ended else '')
            w=dr.textlength(tag,font=FONT);dr.rounded_rectangle((10,10,10+w+20,48),8,fill=(0,0,0));dr.text((20,13),tag,font=FONT,fill=(255,255,255))
            col=(240,140,40) if moving else (150,150,155)
            dr.ellipse((VW-34,16,VW-16,34),fill=col)
            img=np.asarray(pil)[...,::-1].copy()
            st=strips[key].copy();x=int(min(t,d['n']/d['fps'])*PX);cv.line(st,(x,0),(x,SH),(60,60,255),2)
            rows.append(np.vstack([img,st]))
        p.stdin.write(np.vstack(rows).tobytes())
    p.stdin.close();p.wait()
    return out
if __name__=='__main__':main()
