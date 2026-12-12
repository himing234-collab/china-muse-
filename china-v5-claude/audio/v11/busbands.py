"""Which layer carries which band: python3 -I busbands.py <plan> [a b]  (window in seconds relative to the title, default -1 0)."""
import sys, glob, os
import numpy as np, subprocess as sp
from scipy import signal
from pathlib import Path
here=Path(__file__).resolve().parent;SR=48000;t=477/24
plan=sys.argv[1];a,b=(float(sys.argv[2]),float(sys.argv[3])) if len(sys.argv)>3 else (-1,0)
B=[('<60',0,60),('60-250',60,250),('250-1k',250,1000),('1-4k',1000,4000),('>4k',4000,SR/2)]
def rd(p):return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-ac','1','-f','f32le','-']),'<f4').astype(float)
def band(y,lo,hi):
    if lo<=0:return signal.sosfiltfilt(signal.butter(4,hi,'low',fs=SR,output='sos'),y)
    if hi>=SR/2:return signal.sosfiltfilt(signal.butter(4,lo,'high',fs=SR,output='sos'),y)
    return signal.sosfiltfilt(signal.butter(4,[lo,hi],'band',fs=SR,output='sos'),y)
db=lambda x:10*np.log10(np.mean(x**2)+1e-12)
print(f'{plan}: {a:+.2f}..{b:+.2f} s around the title, dBFS after master gain\nbus        all   '+'  '.join(f'{l:>7s}' for l,_,_ in B))
for p in sorted(glob.glob(str(here/'buses'/plan/'*.wav'))):
    y=rd(p);s=slice(int((t+a)*SR),int((t+b)*SR))
    if db(y[s])<-70:continue
    print(f'{os.path.basename(p)[:-4]:8s} {db(y[s]):6.1f}  '+'  '.join(f'{db(band(y,lo,hi)[s]):7.1f}' for l,lo,hi in B))
