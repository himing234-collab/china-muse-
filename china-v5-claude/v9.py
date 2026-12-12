"""V9 renderer: V8's machinery on cut_v9. A shot's `chroma`/`vib`/`deep` set its colour (see with_chroma).
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v9.py [--name v9] | --frames 160 520"""
import sys,json,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
import cut_v9
sys.modules['cut_v8']=cut_v9                    # v8 builds its rows from cut_v8.SHOTS
_argv=sys.argv;sys.argv=[sys.argv[0]]
import v8,v5b
sys.argv=_argv
import numpy as np,cv2 as cv
from v5b import W,H,to8
ROOT=Path(__file__).resolve().parent
VIB,DEEP=.55,5.0     # V9.5: the references' shots are richer (median chroma ~21 vs our 13); lift muted colours more than strong ones
def with_chroma(fn):
    """Per shot: `chroma` scales Lab chroma; `vib` (default VIB) is vibrance, lifting muted colours more than saturated ones;
    `deep` darkens saturated areas a little so strong colours read deep rather than pastel. vib=0 keeps a shot as it is."""
    def g(i,k):
        img=fn(i,k);r=v5b.ROWS[i];c=r.get('chroma',1.);v=r.get('vib',VIB);d=r.get('deep',DEEP)
        if c==1 and not v:return img
        lab=cv.cvtColor(np.ascontiguousarray(img,np.float32),cv.COLOR_RGB2Lab);C=np.hypot(lab[...,1],lab[...,2])
        gain=c*(1+v*np.clip(1-C/95,0,1));lab[...,1]*=gain;lab[...,2]*=gain;C2=C*gain
        if v and d:lab[...,0]-=d*np.clip(C2/60,0,1)*np.clip((lab[...,0]-15)/40,0,1)
        return np.clip(cv.cvtColor(lab,cv.COLOR_Lab2RGB),0,1)
    return g
for kind,fn in list(v5b.FX.items()):v5b.FX[kind]=with_chroma(fn)
frame=v8.frame
if __name__=='__main__':
    a=sys.argv[1:]
    if '--frames' in a:
        for k in map(int,a[a.index('--frames')+1:]):cv.imwrite(str(ROOT/'study'/f'v9-{k}.png'),cv.cvtColor(to8(frame(k)),cv.COLOR_RGB2BGR))
    else:
        name=a[a.index('--name')+1] if '--name' in a else 'v9';path=ROOT/'out'/f'{name}-silent.mp4'
        cmd=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(path)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for k in range(cut_v9.START,cut_v9.END):p.stdin.write(to8(frame(k)).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        info=[dict(r,framing=v5b.framing(r)[2] if 'plate' in r else None) for r in v5b.ROWS]
        (ROOT/f'timeline-{name}.json').write_text(json.dumps(dict(fps=24,frames=[cut_v9.START,cut_v9.END],line=v5b.lock.LINE,shots=info),ensure_ascii=False,indent=1)+'\n')
