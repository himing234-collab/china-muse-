"""V8 renderer: V7 machinery, plus shots taken frame-for-frame from earlier versions the user liked.
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v8.py [--name v8] | --frames 130 204 | --sheet 120 330
kind 'frames': a PNG sequence (src/<frame>.png starting at `first`), moved `dy` px so its crest sits on the shared line."""
import sys,json,subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np,cv2 as cv
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
_argv=sys.argv;sys.argv=[sys.argv[0]]
import cut_v8,cut_v7
cut_v7.SHOTS=cut_v8.SHOTS                       # v7 builds its rows from cut_v7.schedule()
import v5b,v6,v7
sys.argv=_argv
from v5b import W,H,to8
ROWS=cut_v8.schedule();v5b.ROWS=ROWS;v6.ROWS=ROWS;v7.ROWS=ROWS
v5b.LOCK.update(json.loads((ROOT/'lock.json').read_text()))
@lru_cache(maxsize=64)
def png(src,n):
    im=cv.imread(str(ROOT/src/f'{n:03d}.png'));return cv.cvtColor(im,cv.COLOR_BGR2RGB).astype(np.float32)/255
def fx_frames(i,k):
    sh=ROWS[i];img=png(sh['src'],sh['first']+k-sh['start'])
    return cv.warpAffine(img,np.float32([[1,0,0],[0,1,sh.get('dy',0)]]),(W,H),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
_fx_video=v6.fx_video
def fx_video(i,k):
    """vz: scale a clip about an anchor (fraction of the frame) so its edge lands on the shared line; s >= 1 keeps the frame covered."""
    img=_fx_video(i,k);z=ROWS[i].get('vz')
    if not z:return img
    s=z['s'];ax=z.get('ax',.5)*W;ay=z.get('ay',.5)*H
    return cv.warpAffine(img,np.float32([[s,0,ax*(1-s)],[0,s,ay*(1-s)]]),(W,H),flags=cv.INTER_LANCZOS4,borderMode=cv.BORDER_REFLECT)
v5b.FX.update(frames=fx_frames,video=fx_video)
v5b.TITLES=tuple(t for t in cut_v8.TITLES if t[0]!='China')   # v6 took its word timings from cut_v6
frame=v6.frame
if __name__=='__main__':
    a=sys.argv[1:]
    if '--frames' in a:
        for k in map(int,a[a.index('--frames')+1:]):cv.imwrite(str(ROOT/'study'/f'v8-{k}.png'),cv.cvtColor(to8(frame(k)),cv.COLOR_RGB2BGR))
    elif '--sheet' in a:
        lo,hi=map(int,a[a.index('--sheet')+1:a.index('--sheet')+3]);tiles=[]
        for k in range(lo,hi,2):
            t=cv.resize(to8(frame(k)),(320,180),interpolation=cv.INTER_AREA);cv.line(t,(0,91),(320,91),(0,255,255),1);cv.putText(t,str(k),(4,14),cv.FONT_HERSHEY_SIMPLEX,.42,(255,255,0),1);tiles.append(t)
        while len(tiles)%8:tiles.append(np.zeros_like(tiles[0]))
        cv.imwrite(str(ROOT/'study'/'v8-sheet.jpg'),cv.cvtColor(np.vstack([np.hstack(tiles[n:n+8]) for n in range(0,len(tiles),8)]),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,82])
    else:
        name=a[a.index('--name')+1] if '--name' in a else 'v8';path=ROOT/'out'/f'{name}-silent.mp4'
        cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for k in range(cut_v8.START,cut_v8.END):p.stdin.write(to8(frame(k)).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        info=[dict(r,framing=v5b.framing(r)[2] if 'plate' in r else None) for r in ROWS]
        (ROOT/f'timeline-{name}.json').write_text(json.dumps(dict(fps=24,frames=[cut_v8.START,cut_v8.END],line=v5b.lock.LINE,shots=info),ensure_ascii=False,indent=1)+'\n')
