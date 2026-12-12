"""How each track builds to its title and what it does there (python3 -I arc.py [name ...]).
Part 1, per second before the title: level, onsets/s, median gap between onsets, centroid, band levels,
  strongest repeating period of the onset envelope (what the ear takes as the pulse).
Part 2, low band (30-120 Hz): times of its hits, to see whether a kick or drum pulse exists and speeds up.
Part 3, the title in 10 ms steps: level against the last 0.5 s before it, per band; how fast it falls.
Also writes a spectrogram of -8 s .. +3.5 s around the title to arc/<name>.png."""
import sys
from pathlib import Path
import numpy as np, librosa, subprocess as sp
from scipy import signal
here=Path(__file__).resolve().parent; W=here.parents[2]
SR=22050
FILES={'opus':(W/'china-reference/opus.mp4',15.96),'fable':(W/'china-reference/fable.mp4',13.48),
       'v6':(W/'china-v5-claude/audio/score-v6.wav',19.875),'s14':(W/'china-v5-claude/audio/score-v11-K12j.wav',19.875),
       's15':(W/'china-v5-claude/audio/score-v11-K20.wav',19.875)}
for a in sys.argv[1:]:
    if '=' in a:
        k,v=a.split('=');FILES[k]=(W/'china-v5-claude/audio'/f'score-v11-{v}.wav',19.875)
names=[a.split('=')[0] for a in sys.argv[1:]] or list(FILES)
def load(p):return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-ar',str(SR),'-ac','1','-f','f32le','-']),'<f4').astype(float)
def band(y,lo,hi):
    if lo<=0:return signal.sosfiltfilt(signal.butter(4,hi,'low',fs=SR,output='sos'),y)
    if hi>=SR/2:return signal.sosfiltfilt(signal.butter(4,lo,'high',fs=SR,output='sos'),y)
    return signal.sosfiltfilt(signal.butter(4,[lo,hi],'band',fs=SR,output='sos'),y)
def db(x):return 10*np.log10(np.mean(x**2)+1e-12)
B=[('<60',0,60),('60-250',60,250),('250-1k',250,1000),('1-4k',1000,4000),('>4k',4000,SR)]
for name in names:
    p,t=FILES[name];y=load(p);dur=len(y)/SR
    ys={l:band(y,lo,hi) for l,lo,hi in B}
    hop=256;env=librosa.onset.onset_strength(y=y,sr=SR,hop_length=hop);fps=SR/hop
    on=librosa.onset.onset_detect(onset_envelope=env,sr=SR,hop_length=hop,units='time',delta=.06)
    cen=librosa.feature.spectral_centroid(y=y,sr=SR,hop_length=hop)[0]
    print(f'\n===== {name}  title {t}s  length {dur:.2f}s  onsets before title {np.sum(on<t)}')
    print('  s before   level  onsets/s  gap ms  centroid   '+'  '.join(f'{l:>6s}' for l,_,_ in B)+'   pulse ms (strength)')
    for k in range(int(min(t,16)),0,-1):
        a,b=t-k,t-k+1;s=slice(int(a*SR),int(b*SR))
        o=on[(on>=a-.5)&(on<b+.5)];gaps=np.diff(o)
        e=env[int(max(0,a-1.5)*fps):int((b+1.5)*fps)];e=e-e.mean()
        ac=np.correlate(e,e,'full')[len(e)-1:];ac/=ac[0]+1e-12
        lo,hi=int(.09*fps),int(1.3*fps);pk,_=signal.find_peaks(ac[lo:hi]);pk=pk+lo
        top=sorted(pk,key=lambda i:-ac[i])[:2]
        print(f'  -{k:2d}..-{k-1:2d}  {db(y[s]):6.1f}   {len(o)/(b-a+1):5.1f}   {np.median(gaps)*1000 if len(gaps) else 0:5.0f}   {np.median(cen[int(a*fps):int(b*fps)]):6.0f}   '
              +'  '.join(f'{db(ys[l][s]):6.1f}' for l,_,_ in B)+'   '+'  '.join(f'{i/fps*1000:4.0f} ({ac[i]:.2f})' for i in top))
    lowb=band(y,30,120);e=np.abs(signal.hilbert(lowb));e=signal.sosfiltfilt(signal.butter(2,20,'low',fs=SR,output='sos'),e)
    d=np.diff(e,prepend=e[0]);d[d<0]=0;d=signal.sosfiltfilt(signal.butter(2,30,'low',fs=SR,output='sos'),d)
    pk,pr=signal.find_peaks(d,height=d.max()*.12,distance=int(.09*SR))
    hits=pk/SR;hits=hits[(hits>t-14)&(hits<t+3)]
    print('  low-band hits (s before title; + after):',' '.join(f'{h-t:+.2f}' for h in hits))
    print('  gaps between low hits ms:',' '.join(f'{g*1000:.0f}' for g in np.diff(hits[hits<t+.05])))
    st=.01;n=int(st*SR)
    def envd(x,a,b):return np.array([db(x[int(u*SR):int(u*SR)+n]) for u in np.arange(a,b,st)])
    ref={l:db(ys[l][int((t-.5)*SR):int((t-.02)*SR)]) for l,_,_ in B};rf=db(y[int((t-.5)*SR):int((t-.02)*SR)])
    print(f'  title: level of the 0.5 s before = {rf:.1f} dBFS; rows are dB against that, per band against its own')
    print('    t        all    '+'  '.join(f'{l:>6s}' for l,_,_ in B))
    for u in [-1.5,-1.0,-.75,-.5,-.4,-.3,-.2,-.15,-.1,-.05,0,.05,.1,.15,.2,.3,.4,.5,.6,.8,1.0,1.2,1.4,1.6,1.8,2.0,2.5,3.0]:
        if t+u+.05>dur:break
        s=slice(int((t+u)*SR),int((t+u+.05)*SR))
        print(f'   {u:+5.2f}  {db(y[s])-rf:6.1f}   '+'  '.join(f'{db(ys[l][s])-ref[l]:6.1f}' for l,_,_ in B))
    post=envd(y,t,min(dur-.02,t+3.4))-rf;sm=np.convolve(post,np.ones(5)/5,'same')
    ipk=int(np.argmax(sm[:25]));row=[]
    for th in (-6,-10,-20,-30):
        w=np.where(sm[ipk:]<sm[ipk]+th)[0];row.append(f'{th} dB at +{(ipk+w[0])*st:.2f}s' if len(w) else f'{th} dB never')
    lo_i=int(np.argmin(sm[:300])) if len(sm)>300 else int(np.argmin(sm))
    print(f'  after title: peak {sm[ipk]:+.1f} dB at +{ipk*st:.2f}s; falls '+', '.join(row)+f'; lowest {sm[lo_i]:+.1f} dB at +{lo_i*st:.2f}s')
    pre=envd(y,t-3,t)-rf;print('  last 3 s in 0.25 s steps:',' '.join(f'{np.mean(pre[i:i+25]):+.1f}' for i in range(0,300,25)))
    try:
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        a=max(0,t-8);b=min(dur,t+3.5);z=y[int(a*SR):int(b*SR)]
        S=librosa.amplitude_to_db(np.abs(librosa.stft(z,n_fft=2048,hop_length=256)),ref=np.max)
        fig,ax=plt.subplots(2,1,figsize=(16,8),gridspec_kw=dict(height_ratios=[3,1]),sharex=True)
        librosa.display.specshow(S,sr=SR,hop_length=256,x_axis='time',y_axis='log',ax=ax[0],vmin=-70,vmax=0,cmap='magma')
        ax[0].axvline(t-a,color='c',lw=1);ax[0].set_title(f'{name}: {a:.1f}..{b:.1f}s, title at cyan line')
        tt=np.arange(len(z))/SR;r=librosa.feature.rms(y=z,frame_length=1024,hop_length=256)[0]
        ax[1].plot(np.arange(len(r))*256/SR,20*np.log10(r+1e-6));ax[1].axvline(t-a,color='c',lw=1);ax[1].set_ylim(-70,0);ax[1].grid(alpha=.3)
        for o in on[(on>=a)&(on<b)]:ax[1].axvline(o-a,color='r',lw=.4,alpha=.5)
        fig.tight_layout();fig.savefig(here/'arc'/f'{name}.png',dpi=70);plt.close(fig)
    except Exception as ex:print('  (no picture:',ex,')')
