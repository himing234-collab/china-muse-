"""The melody of a take as notes, so phrases can be cut on note boundaries and retuned into our key:
python3 -I notes.py <stem>[:start:end] [shift_semitones] [...]
pYIN on the harmonic part (the loudest pitched line: voice or fiddle); prints each held pitch with its start, length,
pitch (note name and cents), level, and vibrato depth; with a shift, also the note it becomes. Gaps are rests."""
import sys
from pathlib import Path
import numpy as np, librosa, subprocess as sp
here=Path(__file__).resolve().parent;SR=22050;HOP=256
NN=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def name(m):r=int(round(m));return f'{NN[r%12]}{r//12-1}{(m-r)*100:+.0f}'
def load(p,a=None,b=None):
    cmd=['ffmpeg','-v','error']+(['-ss',str(a),'-to',str(b)] if a is not None else [])+['-i',str(p),'-ar',str(SR),'-ac','1','-f','f32le','-']
    return np.frombuffer(sp.check_output(cmd),'<f4').astype(float)
args=sys.argv[1:];i=0
while i<len(args):
    spec=args[i];i+=1;shift=0.0
    if i<len(args):
        try:shift=float(args[i]);i+=1
        except ValueError:pass
    stem,*rng=spec.split(':');a,b=(float(rng[0]),float(rng[1])) if rng else (None,None)
    p=next((here/'gen').glob(stem+'.*[3v]')) if not Path(stem).exists() else Path(stem);y=load(p,a,b);t0=a or 0
    f0,vf,vp=librosa.pyin(y,fmin=110,fmax=1600,sr=SR,hop_length=HOP,frame_length=2048,fill_na=np.nan)
    rms=librosa.feature.rms(y=y,frame_length=2048,hop_length=HOP)[0];m=librosa.hz_to_midi(f0);fps=SR/HOP
    print(f'\n== {spec}  shift {shift:+.2f}: start  len   pitch        level  vibrato   ->')
    j=0;n=len(m)
    while j<n:
        if not np.isfinite(m[j]) or vp[j]<.35:j+=1;continue
        k=j;med=m[j]
        while k+1<n and np.isfinite(m[k+1]) and vp[k+1]>=.2 and abs(m[k+1]-np.median(m[j:k+1]))<.8:k+=1
        if (k-j)/fps>=.09:
            s=m[j:k+1];med=float(np.median(s));lv=20*np.log10(np.sqrt(np.mean(rms[j:k+1]**2))+1e-9)
            print(f'   {t0+j/fps:6.2f} {(k-j+1)/fps:5.2f}  {name(med):9s}  {lv:6.1f}  {np.std(s)*100:5.0f}c   '+(name(med+shift) if shift else ''))
        j=k+1
