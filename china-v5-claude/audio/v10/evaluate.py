"""Acceptance numbers for one candidate orchestral recording (see 音乐分析.md, 方案三).
python3 -I evaluate.py <audio> [bpm_guess]
Prints and writes <audio>.eval.json: tempo grid fit, bar phase, key, pentatonic share, onset tightness."""
import sys, json
from pathlib import Path
import numpy as np, librosa, subprocess as sp

SR=22050; HOP=128
N=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
MAJ=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
MIN=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
GONG=[0,2,4,7,9]

def load(p,sr=SR):
    raw=sp.check_output(['ffmpeg','-v','error','-i',str(p),'-ar',str(sr),'-ac','1','-f','f32le','-'])
    return np.frombuffer(raw,'<f4').copy()

def fit_grid(y,bpm_guess=116.0,span=.03):  # search bpm_guess ±span
    """Beat period and phase that best explain the percussive onsets (fine search)."""
    yp=librosa.effects.percussive(y,margin=2)
    env=librosa.onset.onset_strength(y=yp,sr=SR,hop_length=HOP)
    t=librosa.times_like(env,sr=SR,hop_length=HOP)
    def score(q,phase):
        g=np.arange(phase,t[-1],q); idx=np.clip(np.round(g*SR/HOP).astype(int),0,len(env)-1)
        return env[idx].mean()
    best=(0,None,None)
    for bpm in np.arange(bpm_guess*(1-span),bpm_guess*(1+span),.02):
        q=60/bpm
        for ph in np.arange(0,q,.004):
            s=score(q,ph)
            if s>best[0]:best=(s,q,ph)
    _,q,ph=best
    # refine phase at 1 ms
    phs=np.arange(ph-.006,ph+.006,.001); ph=phs[int(np.argmax([score(q,p) for p in phs]))]
    on=librosa.onset.onset_detect(onset_envelope=env,sr=SR,hop_length=HOP,units='time',delta=.07)
    k=np.round((on-ph)/q); d=(on-(ph+k*q))*1000
    near=np.abs(d)<=60
    med=float(np.median(d[near])) if near.any() else 0.0
    # anchor = where this onset detector puts the beats; the film check uses the same detector
    anchor=ph+med/1000
    k=np.round((on-anchor)/q); d2=(on-(anchor+k*q))*1000
    return dict(bpm=60/q,q=q,phase=ph,anchor=anchor,onsets=len(on),on_beat_share=float(np.mean(np.abs(d2)<=25)),
                median_offset_ms=med,abs_dev_ms=float(np.median(np.abs(d2[np.abs(d2)<=60]))) if near.any() else None), env, t

def bar_phase(y,g):
    """Which beat (mod 4) carries the strongest low-frequency attacks."""
    lo=librosa.onset.onset_strength(y=y,sr=SR,hop_length=HOP,fmax=200,n_mels=32)
    beats=np.arange(g['anchor']%g['q'],len(y)/SR,g['q']); idx=np.clip(np.round(beats*SR/HOP).astype(int),0,len(lo)-1)
    s=[lo[idx[m::4]].mean() for m in range(4)]
    m=int(np.argmax(s)); return dict(downbeat_index_mod4=m,first_downbeat=float(beats[m]),strength_by_mod4=[round(float(x),3) for x in s])

def chroma(y,a=0,b=None,fmin='C2',octs=5):
    seg=y[int(a*SR):(int(b*SR) if b else None)]
    h=librosa.effects.harmonic(seg,margin=2)
    tun=float(librosa.estimate_tuning(y=h,sr=SR,bins_per_octave=36))
    c=librosa.feature.chroma_cqt(y=h,sr=SR,fmin=librosa.note_to_hz(fmin),n_octaves=octs,bins_per_octave=36,tuning=tun).sum(1)
    return c/c.sum(),tun

def key_of(c):
    res=[]
    for k in range(12):
        res.append((float(np.corrcoef(c,np.roll(MAJ,k))[0,1]),N[k]+' major'));res.append((float(np.corrcoef(c,np.roll(MIN,k))[0,1]),N[k]+' minor'))
    res.sort(reverse=True);return res[:3]

def pent(c,gong=None):
    best=max(range(12),key=lambda g:sum(c[(g+i)%12] for i in GONG))
    share=lambda g:float(sum(c[(g+i)%12] for i in GONG))
    out=dict(best_gong=N[best],best_share=share(best))
    if gong is not None: out[f'{N[gong]}_gong_share']=share(gong)
    return out

if __name__=='__main__':
    p=Path(sys.argv[1]); guess=float(sys.argv[2]) if len(sys.argv)>2 else 116.0
    y=load(p); dur=len(y)/SR
    g,env,t=fit_grid(y,guess)
    bp=bar_phase(y,g)
    c,tun=chroma(y)
    kk=key_of(c); pc=pent(c,gong=2)
    win=[]
    for a in np.arange(0,dur-5,5):
        cw,_=chroma(y,a,min(dur,a+10))
        rms=float(np.sqrt(np.mean(y[int(a*SR):int((a+5)*SR)]**2)))
        win.append(dict(t=float(a),db=round(20*np.log10(rms+1e-9),1),key=key_of(cw)[0],pent=pent(cw,gong=2)))
    r=dict(file=p.name,duration=round(dur,2),tuning_semitones=round(tun,3),grid=g,bars=bp,key_top3=kk,pentatonic=pc,
           chroma={N[i]:round(float(c[i]),3) for i in np.argsort(-c)},windows=win)
    Path(str(p)+'.eval.json').write_text(json.dumps(r,indent=1,ensure_ascii=False))
    print(f"{p.name}: {dur:.1f}s  tempo {g['bpm']:.2f} BPM, beat anchor {g['anchor']:.3f}s, onsets within 25 ms of a beat {g['on_beat_share']:.0%}, spread {g['abs_dev_ms']:.0f} ms")
    print(f"  bars: first downbeat {bp['first_downbeat']:.3f}s (mod4 strengths {bp['strength_by_mod4']})")
    print(f"  key: "+' | '.join(f'{n} {r_:.2f}' for r_,n in kk)+f";  tuning {tun:+.2f} st")
    print(f"  pentatonic: best {pc['best_gong']}宫 {pc['best_share']:.0%}, D宫 {pc['D_gong_share']:.0%};  chroma "+' '.join(f'{k}{v*100:.0f}' for k,v in list(r['chroma'].items())[:7]))
    for w in win: print(f"   {w['t']:5.1f}s {w['db']:6.1f} dB  {w['key'][1]:9s} {w['key'][0]:.2f}  best {w['pent']['best_gong']}宫 {w['pent']['best_share']:.0%}  D宫 {w['pent']['D_gong_share']:.0%}")
