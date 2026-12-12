"""Acceptance numbers for the v11 Lyria clips: python3 -I takes.py [stem ...]  (default: every gen/*.wav)
Key, tuning, pentatonic fit, level and onset-density curve; for bell takes, every strike with its pitch."""
import sys
from pathlib import Path
import numpy as np, librosa
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v10'))
from evaluate import load, chroma, key_of, pent, SR, N   # same yardstick as the v10 takes

def strikes(y,dt=.35):
    """Onsets with peak level and the strongest partial 150-2500 Hz in the first dt seconds (a bell's strike tone)."""
    on=librosa.onset.onset_detect(y=y,sr=SR,hop_length=256,units='time',backtrack=False,delta=.12)
    out=[]
    for i,t in enumerate(on):
        a=int(t*SR); b=int(min(len(y),(t+dt)*SR)); w=y[a:b]
        if len(w)<2048: continue
        S=np.abs(np.fft.rfft(w*np.hanning(len(w)),n=1<<16)); f=np.fft.rfftfreq(1<<16,1/SR)
        m=(f>=150)&(f<=2500); k=np.argmax(S*m); hz=f[k]
        nxt=on[i+1] if i+1<len(on) else len(y)/SR
        out.append(dict(t=round(float(t),3),gap=round(float(nxt-t),2),peak_db=round(20*np.log10(np.abs(w).max()+1e-9),1),
                        hz=round(float(hz),1),note=librosa.hz_to_note(hz,cents=True)))
    return out

def report(p):
    y=load(p); d=len(y)/SR
    c,tun=chroma(y); k=key_of(c); pc=pent(c)
    print(f'== {p.stem}: {d:.1f} s, tuning {tun:+.2f} st, key {k[0][1]} {k[0][0]:.2f} (next {k[1][1]} {k[1][0]:.2f}), '
          f'pentatonic best {pc["best_gong"]}宫 {pc["best_share"]:.0%};  chroma '+' '.join(f'{N[i]}{c[i]*100:.0f}' for i in np.argsort(-c)[:7]))
    on=librosa.onset.onset_detect(y=y,sr=SR,hop_length=256,units='time',delta=.07)
    rows=[]
    for a in np.arange(0,d-1e-6,3):
        w=y[int(a*SR):int(min(d,a+3)*SR)]
        rows.append(f'{a:4.0f}s {20*np.log10(np.sqrt(np.mean(w**2))+1e-9):6.1f}dB {np.sum((on>=a)&(on<a+3))/3:4.1f}/s')
    print('   level / onsets per 3 s: '+' | '.join(rows))
    if p.stem.startswith('bell'):
        for s in strikes(y): print(f"   strike {s['t']:6.2f}s  gap {s['gap']:4.2f}  {s['peak_db']:6.1f} dBFS  {s['hz']:7.1f} Hz  {s['note']}")

if __name__=='__main__':
    ps=[next((here/'gen').glob(f'{s}.*[3v]')) for s in sys.argv[1:]] or sorted(p for p in (here/'gen').iterdir() if p.suffix in ('.wav','.mp3'))
    for p in ps: report(p)
