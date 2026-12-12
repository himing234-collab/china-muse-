"""Every stroke in a percussion or bell take, with what it probably is:
python3 -I strokes.py <stem> [min_gap_s]
For each onset: time, gap to the next onset, peak, ring time (until -30 dB or the next onset), spectral centroid,
noisiness (spectral flatness), dominant partial and its glide from 0.05 s to 0.4 s after the attack (opera big gong
falls, small gong rises), and a guess: big gong / small gong / cymbal / clapper drum / drum / bell."""
import sys
from pathlib import Path
import numpy as np, librosa, subprocess as sp
here=Path(__file__).resolve().parent; SR=44100
def load(p):return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-ar',str(SR),'-ac','1','-f','f32le','-']),'<f4').copy()
def peak_hz(w):
    S=np.abs(np.fft.rfft(w*np.hanning(len(w)),n=1<<16));f=np.fft.rfftfreq(1<<16,1/SR);m=(f>=60)&(f<=4000)
    return f[np.argmax(S*m)]
def analyse(p,min_gap=0.0):
    y=load(p);on=librosa.onset.onset_detect(y=y,sr=SR,hop_length=256,units='time',delta=.1,backtrack=False)
    rows=[]
    for i,t in enumerate(on):
        nxt=on[i+1] if i+1<len(on) else len(y)/SR
        a=int(t*SR);w=y[a:int(min(nxt,t+3)*SR)]
        if len(w)<int(.06*SR):continue
        pk=np.abs(w[:int(.05*SR)]).max();e=np.abs(w)
        n=int(.01*SR);envl=np.array([e[k:k+n].max() for k in range(0,len(e)-n,n)])
        below=np.where(envl<pk*10**(-30/20))[0];ring=(below[0]*n/SR) if len(below) else len(w)/SR
        c=float(librosa.feature.spectral_centroid(y=w[:int(.15*SR)],sr=SR).mean())
        fl=float(librosa.feature.spectral_flatness(y=w[:int(.15*SR)]).mean())
        f1=peak_hz(w[int(.02*SR):int(.12*SR)]) if len(w)>int(.12*SR) else np.nan
        f2=peak_hz(w[int(.30*SR):int(.45*SR)]) if len(w)>int(.45*SR) else np.nan
        glide=12*np.log2(f2/f1) if f1==f1 and f2==f2 else np.nan
        if fl>.08:guess='cymbal'
        elif ring<.12 and c>1500:guess='clapper'
        elif glide==glide and glide<-.4:guess='big gong'
        elif glide==glide and glide>.4:guess='small gong'
        elif c<900:guess='drum'
        else:guess='bell/tone'
        rows.append((t,nxt-t,20*np.log10(pk+1e-9),ring,c,fl,f1,glide,guess))
    print(f'== {p.name}: {len(rows)} strokes')
    for t,g,pk,ring,c,fl,f1,gl,guess in rows:
        if g<min_gap:continue
        print(f'  {t:6.2f}s gap {g:5.2f}  {pk:6.1f} dBFS  ring {ring:4.2f}s  centroid {c:5.0f}  flat {fl:.3f}  '
              f'{f1:7.1f} Hz {librosa.hz_to_note(f1) if f1==f1 else "-":>4} glide {gl:+5.2f} st  {guess}')
if __name__=='__main__':
    p=next((here/'gen').glob(sys.argv[1]+'.*[3v]'))
    analyse(p,float(sys.argv[2]) if len(sys.argv)>2 else 0.0)
