"""What is in a generated take, second by second, so its parts can be chosen and placed:
python3 -I pick.py <stem> [...]
Key and tuning of the whole take; per second: level, onsets, brightness, strongest pitch classes, bass note, and how
much of the top (above 6 kHz) is noise-like bursts (the scratchy kind); tempo with its steadiness; loudest moment;
silences. For sweeps (gliss takes): every rise of the centroid with its start, length and span."""
import sys
from pathlib import Path
import numpy as np, librosa, subprocess as sp
from scipy import signal
here=Path(__file__).resolve().parent;SR=22050
N=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
MAJ=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]);MIN=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
def load(p):return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-ar',str(SR),'-ac','1','-f','f32le','-']),'<f4').astype(float)
for stem in sys.argv[1:]:
    p=next((here/'gen').glob(stem+'.*[3v]'));y=load(p);dur=len(y)/SR
    h=librosa.effects.harmonic(y,margin=2);tun=float(librosa.estimate_tuning(y=h,sr=SR,bins_per_octave=36))
    C=librosa.feature.chroma_cqt(y=h,sr=SR,hop_length=512,bins_per_octave=36,tuning=tun);fps=SR/512
    Cl=librosa.feature.chroma_cqt(y=h,sr=SR,hop_length=512,fmin=librosa.note_to_hz('C1'),n_octaves=3,bins_per_octave=36,tuning=tun)
    c=C.sum(1);c/=c.sum();ks=sorted([(float(np.corrcoef(c,np.roll(MAJ,k))[0,1]),N[k]+' major') for k in range(12)]+[(float(np.corrcoef(c,np.roll(MIN,k))[0,1]),N[k]+' minor') for k in range(12)],reverse=True)
    env=librosa.onset.onset_strength(y=y,sr=SR,hop_length=256);on=librosa.onset.onset_detect(onset_envelope=env,sr=SR,hop_length=256,units='time',delta=.06)
    tempo,beats=librosa.beat.beat_track(onset_envelope=env,sr=SR,hop_length=256,units='time');ibi=np.diff(beats)
    cen=librosa.feature.spectral_centroid(y=y,sr=SR,hop_length=512)[0]
    hf=signal.sosfiltfilt(signal.butter(4,6000,'high',fs=SR,output='sos'),y);e=np.abs(signal.hilbert(hf));e=signal.sosfiltfilt(signal.butter(2,40,'low',fs=SR,output='sos'),e)
    print(f'\n== {stem}: {dur:.1f}s  key {ks[0][1]} {ks[0][0]:.2f} (then {ks[1][1]} {ks[1][0]:.2f})  tuning {tun*100:+.0f} cents  tempo {float(np.atleast_1d(tempo)[0]):.1f} BPM, beat gaps {np.median(ibi)*1000:.0f} ms +-{np.std(ibi)*1000:.0f}' if len(ibi)>2 else f'\n== {stem}: {dur:.1f}s key {ks[0][1]} {ks[0][0]:.2f}')
    print('   s   level  onsets  centroid  top-burst/s  pitch classes        bass')
    for s in range(int(dur)):
        a,b=int(s*SR),int((s+1)*SR);rms=20*np.log10(np.sqrt(np.mean(y[a:b]**2))+1e-9)
        cc=C[:,int(s*fps):int((s+1)*fps)].sum(1);cc/=cc.sum()+1e-9;cl=Cl[:,int(s*fps):int((s+1)*fps)].sum(1);cl/=cl.sum()+1e-9
        pk,_=signal.find_peaks(e[a:b],height=max(e.max()*.15,1e-5),distance=int(.04*SR))
        print(f'  {s:2d}  {rms:6.1f}   {int(np.sum((on>=s)&(on<s+1))):2d}    {np.median(cen[int(s*fps):int((s+1)*fps)]):6.0f}     {len(pk):2d}      '+' '.join(f'{N[i]}{cc[i]*100:.0f}' for i in np.argsort(-cc)[:4])+'   '+' '.join(f'{N[i]}{cl[i]*100:.0f}' for i in np.argsort(-cl)[:2]))
    if 'gliss' in stem:      # sweeps: stretches where the centroid keeps rising
        r=librosa.feature.rms(y=y,frame_length=1024,hop_length=512)[0];cs=np.convolve(cen,np.ones(5)/5,'same');loud=r>r.max()*.05
        i=0;print('   upward sweeps (start, length, centroid from -> to, peak level):')
        while i<len(cs)-3:
            if loud[i] and cs[i+2]>cs[i]*1.05:
                j=i
                while j+2<len(cs) and loud[j] and cs[j+2]>cs[j]*1.01:j+=1
                if (j-i)/fps>=.25 and cs[j]>cs[i]*1.8:print(f'     {i/fps:6.2f}s  {(j-i)/fps:4.2f}s  {cs[i]:5.0f} -> {cs[j]:5.0f} Hz  {20*np.log10(r[i:j+1].max()+1e-9):6.1f} dB')
                i=j+1
            else:i+=1
