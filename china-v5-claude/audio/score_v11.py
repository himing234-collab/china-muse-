"""V11 score: the Opus shape (音乐分析.md 第 8、10 节) played by Chinese instruments, cuts unchanged.
One held bass note; the 2-5-3 motif on the first three cuts; sheng, guzheng and sub thicken toward the title;
everything drops at the title and one low note comes back 1.34 s later.
python3 -I audio/score_v11.py <plan>   ->  audio/score-v11-<plan>.wav, audio/score-v11-<plan>-cues.json,
                                            buses in audio/v11/buses/<plan>/
Sources: v11/gen/zheng1.mp3 and sheng1.mp3 (Lyria 3 clip, 2026-11-30), china-v2/guqin.wav. Key F# major pentatonic:
zheng1 is already in F# (no shift), sheng1's steady 1.5-6.7 s (Bb F G over Eb = 5 2 3) goes up 3 semitones."""
from pathlib import Path
import json, re, sys, subprocess as sp
import numpy as np
from scipy import signal

root=Path(__file__).resolve().parent; work=root.parent.parent; gen=root/'v11'/'gen'
rate=48000; dur=24; N=rate*dur; T=np.arange(N)/rate; title=477/24
c1,c2,c3=55/24,80/24,105/24                     # first three cuts
def amp(db):return 10**(np.asarray(db)/20)
def env(nodes):return amp(np.interp(T,*zip(*nodes)))[:,None]
def read(p):
    raw=sp.check_output(['ffmpeg','-v','error','-i',str(p),'-ar',str(rate),'-ac','2','-f','f32le','-'])
    return np.frombuffer(raw,'<f4').reshape(-1,2).copy()
def low(x,hz,o=3):return signal.sosfilt(signal.butter(o,hz,fs=rate,output='sos'),x,axis=0)
def high(x,hz,o=2):return signal.sosfilt(signal.butter(o,hz,'high',fs=rate,output='sos'),x,axis=0)
def norm(x):
    n=480;return x/(np.max(np.mean(x[:len(x)//n*n].reshape(-1,n,2)**2,axis=(1,2)))**.5+1e-8)
def take(x,start,end,seconds,threshold=.2):
    """seconds of x from the attack found between start and end, level-normalised"""
    w=x[round(start*rate):round(end*rate)];n=64
    rms=np.sqrt((w[:len(w)//n*n].reshape(-1,n,2)**2).mean((1,2)))
    i=round(start*rate)+max(0,np.where(rms>=threshold*rms.max())[0][0]*n-48)
    return norm(x[i:i+round(seconds*rate)])
def gate(x,tail):
    y=x.copy();n=min(round(tail*rate),len(y));y[-n:]*=np.linspace(1,0,n)[:,None]**2
    y[:64]*=np.linspace(0,1,64)[:,None];return y
def tune(x,semi):                                # resampling: a bell or string a few semitones smaller or larger
    if not semi:return x
    coords=np.arange(0,len(x)-1,2**(semi/12))
    return np.stack([np.interp(coords,np.arange(len(x)),v) for v in x.T],axis=1)
def put(bus,t,x,db,pan=0,tail=.065):
    i=round(t*rate);x=gate(x,tail);n=min(len(bus)-i,len(x))
    if n>0:bus[i:i+n]+=x[:n]*amp(db)*np.sqrt([1-pan,1+pan])
def stereo_room(src,decay,send,seed):
    rng=np.random.default_rng(seed);t=np.arange(round(rate*decay*7))/rate;y=np.empty_like(src)
    for c in range(2):
        ir=low(rng.normal(size=len(t)),4600)*np.exp(-t/decay);ir[:round(rate*.023)]=0;ir*=send/np.linalg.norm(ir)
        y[:,c]=signal.fftconvolve(src[:,c],ir)[:len(src)]
    return y
def loop(x,a,b,start,end,xf,seed):
    """a continuous bed from x[a:b]: random chunks joined with equal-power crossfades of xf s, laid from start to end"""
    rng=np.random.default_rng(seed);out=np.zeros((N,2));src=x[round(a*rate):round(b*rate)];L=len(src);f=round(xf*rate)
    t=round(start*rate);fi=np.sin(np.linspace(0,np.pi/2,f))[:,None];fo=np.cos(np.linspace(0,np.pi/2,f))[:,None]
    while t<round(end*rate):
        n=int(rng.uniform(.55,.85)*L);s=int(rng.uniform(0,L-n));c=src[s:s+n].copy();c[:f]*=fi;c[-f:]*=fo
        m=min(N-t,n);out[t:t+m]+=c[:m];t+=n-f
    return out
def sine(f,phase=0):return np.sin(2*np.pi*f*T+phase)[:,None]*np.ones((1,2))
def peak(x,f0,gain_db,q=1.0):                    # one bell-shaped EQ band
    A=10**(gain_db/40);w=2*np.pi*f0/rate;al=np.sin(w)/(2*q);b=np.array([1+al*A,-2*np.cos(w),1-al*A]);a=np.array([1+al/A,-2*np.cos(w),1-al/A])
    return signal.lfilter(b/a[0],a/a[0],x,axis=0)

ZH=read(gen/'zheng1.mp3'); SH=read(gen/'sheng1.mp3'); QIN=read(work/'china-v2/guqin.wav')
# clean guzheng tones in zheng1 (purity 0.7-0.9, nothing else sounding): onset, ring until the next onset
ZN={'A#5':(2.10,.98),'G#5':(3.12,.98),'F#5':(4.13,.47),'D#5':(5.13,.92),'C#5':(7.11,.98),'G#4':(12.03,1.05),'F#4':(13.11,3.1)}
def zn(name,semi=0):
    t,l=ZN[name];return tune(take(ZH,t-.03,t+.12,l),semi)

PLANS={
 'O1':dict(lag=.045,
    motif=[(c1,'G#5',0,-13,.15),(c2,'C#5',0,-14,-.15),(c3,'F#4',4,-15,.08)],          # 2-5-3: G#5 C#5 A#4
    later=[(6.50,'G#5',0,-22,.2),(8.55,'C#5',0,-23,-.2),(10.60,'F#4',4,-23,.1),(12.66,'G#5',0,-21,.25),(12.66,'G#4',0,-25,-.25),
           (14.72,'C#5',0,-20,-.2),(15.72,'F#4',4,-20,.15),(16.72,'G#5',0,-19,.2),(16.72,'G#4',0,-23,-.2),(17.68,'C#5',0,-19,-.15),
           (18.34,'F#4',4,-19,.1),(18.80,'G#5',0,-18,.2),(19.21,'D#5',0,-19,-.1),(19.43,'C#5',0,-19,.15)],
    drone=[(0,-90),(1.5,-60),(2.4,-34),(6.6,-27),(13.2,-21),(19.8,-15),(19.875,-90)],
    sheng=dict(a=1.5,b=6.7,semi=3,start=4.3,env=[(4.3,-60),(5.4,-32),(9.5,-23),(15.7,-16),(19.2,-11),(19.86,-10),(19.875,-90)],hp=170,bright=(8,18)),
    zheng=[dict(src=16.32,at=9.20,env=[(9.2,-36),(11,-28),(15.7,-21),(19.3,-16),(19.86,-15),(19.875,-90)],hp=180)],
    qin_open=(0.20,-17), qin_tail=(title+1.335,-13),
    drop=dict(t=title+1.335,f0=58,f1=33,db=-9,decay=2.2),
    coda=[(22.45,'C#5',0,-19,-.1),(23.22,'F#4',0,-22,.1)],
    rev=dict(motif=(.9,.34),sheng=(1.3,.22),zheng=(.8,.2),qin=(1.2,.3))),
}
# O2: quieter opening, and a second guzheng line (zheng1's sparse first half) from 5.45 s so the middle thickens
PLANS['O2']=dict(PLANS['O1'],qin_open=(0.20,-24),
    later=[(6.50,'G#5',0,-22,.2),(10.60,'F#4',4,-23,.1),(14.72,'C#5',0,-20,-.2),(15.72,'F#4',4,-20,.15),(16.72,'G#5',0,-19,.2),
           (16.72,'G#4',0,-23,-.2),(17.68,'C#5',0,-19,-.15),(18.80,'G#5',0,-18,.2),(19.21,'D#5',0,-19,-.1),(19.43,'C#5',0,-19,.15)],
    drone=[(0,-90),(1.5,-62),(2.4,-38),(6.6,-30),(13.2,-22),(19.8,-15),(19.875,-90)],
    sheng=dict(PLANS['O1']['sheng'],env=[(4.3,-60),(5.4,-30),(9.5,-20),(15.7,-15),(19.2,-10),(19.86,-9),(19.875,-90)]),
    zheng=[dict(src=0.06,at=5.43,env=[(5.4,-30),(9.5,-24),(15.7,-21),(19.3,-19),(19.86,-19),(19.875,-90)],hp=200),
           dict(src=16.32,at=9.20,env=[(9.2,-30),(11,-24),(15.7,-19),(19.3,-15),(19.86,-14),(19.875,-90)],hp=180)])

# O3: more contrast between the opening and the title (the Opus build is about 12 dB), denser middle
PLANS['O3']=dict(PLANS['O2'],
    motif=[(c1,'G#5',0,-17,.15),(c2,'C#5',0,-18,-.15),(c3,'F#4',4,-19,.08)],
    drone=[(0,-90),(1.5,-64),(2.4,-41),(6.6,-31),(13.2,-22),(19.8,-15),(19.875,-90)],
    sheng=dict(PLANS['O1']['sheng'],env=[(4.3,-60),(5.4,-32),(9.5,-17),(15.7,-13),(19.2,-9),(19.86,-8),(19.875,-90)]),
    zheng=[dict(src=0.06,at=5.43,env=[(5.4,-28),(8,-21),(13.2,-18),(19.3,-17),(19.86,-17),(19.875,-90)],hp=200),
           dict(src=16.32,at=9.20,env=[(9.2,-26),(11,-19),(15.7,-16),(19.3,-13),(19.86,-12),(19.875,-90)],hp=180)])

# O4: zheng1's denser half from 7.0 s (its end lands on the title), louder middle
PLANS['O4']=dict(PLANS['O3'],
    sheng=dict(PLANS['O1']['sheng'],env=[(4.3,-60),(5.4,-30),(8,-17),(13.2,-13),(19.2,-9),(19.86,-8),(19.875,-90)]),
    zheng=[dict(src=0.06,at=5.43,env=[(5.4,-28),(8,-21),(13.2,-18),(19.3,-17),(19.86,-17),(19.875,-90)],hp=200),
           dict(src=16.32,at=7.00,env=[(7.0,-26),(9,-19),(13.2,-16),(19.3,-13),(19.86,-12),(19.875,-90)],hp=180)])

# O5: middle up ~2 dB, guzheng less masked in the last third, a few more guzheng tones before the title
PLANS['O5']=dict(PLANS['O4'],
    later=PLANS['O2']['later']+[(17.20,'F#5',0,-20,-.1),(18.14,'A#5',0,-21,.15),(18.56,'G#4',0,-21,-.2),(19.00,'F#5',0,-20,.1),(19.64,'G#5',0,-19,-.15)],
    sheng=dict(PLANS['O1']['sheng'],env=[(4.3,-60),(5.4,-30),(8,-15),(13.2,-12),(19.2,-9.5),(19.86,-9),(19.875,-90)]),
    zheng=[dict(src=0.06,at=5.43,env=[(5.4,-28),(8,-20),(13.2,-17),(19.3,-15),(19.86,-15),(19.875,-90)],hp=200),
           dict(src=16.32,at=7.00,env=[(7.0,-26),(9,-17),(13.2,-15),(19.3,-11),(19.86,-10),(19.875,-90)],hp=180)])

# O6: most of the growth early, as in Opus (first -> middle third about +9 dB, middle -> last about +4 dB)
PLANS['O6']=dict(PLANS['O5'],
    drone=[(0,-90),(1.5,-64),(2.4,-41),(6.6,-29),(13.2,-20),(19.8,-13),(19.875,-90)],
    sheng=dict(PLANS['O1']['sheng'],env=[(4.3,-60),(5.4,-28),(8,-12.5),(13.2,-10.5),(19.2,-9.5),(19.86,-9),(19.875,-90)]),
    zheng=[dict(src=0.06,at=5.43,env=[(5.4,-27),(8,-18),(13.2,-16),(19.3,-15),(19.86,-15),(19.875,-90)],hp=200),
           dict(src=16.32,at=7.00,env=[(7.0,-24),(9,-15),(13.2,-13.5),(19.3,-11),(19.86,-10),(19.875,-90)],hp=180)])

# O7: after the title the sub falls about 22 dB instead of vanishing; the returning low note is quieter and dark
PLANS['O7']=dict(PLANS['O6'],
    drone=[(0,-90),(1.5,-64),(2.4,-41),(6.6,-29),(13.2,-20),(19.8,-13),(19.86,-13),(19.93,-35),(21.2,-46),(24,-60)],
    drop=dict(PLANS['O1']['drop'],db=-15), qin_tail=(title+1.335,-21), qin_tail_lp=1800)

def finish(name,buses,rooms,ev,limit=.85,clip=None):
    mix=sum(buses.values())+rooms
    mix[-round(.25*rate):]*=np.linspace(1,0,round(.25*rate))[:,None]
    ff=['ffmpeg','-hide_banner','-f','f32le','-ar',str(rate),'-ac','2','-i','pipe:0'];raw=mix.astype('<f4').tobytes()
    m=sp.run(ff+['-af','loudnorm=I=-14.8:TP=-1.3:print_format=json','-f','null','-'],input=raw,stderr=sp.PIPE,check=True)
    gain=-14.8-float(json.loads(re.findall(r'\{[^{}]*\}',m.stderr.decode())[-1])['input_i'])
    out=root/f'score-v11-{name}.wav'
    for _ in range(3):           # percussion loses loudness in the limiter: measure the limited file and correct
        if clip:                 # (knee, ceiling): peaks are rounded off sample by sample, so the limiter no longer ducks the title stroke
            k,c=clip;x=signal.resample_poly(mix*amp(gain),4,1,axis=0);a=np.abs(x)   # at 4x the sample rate: no aliasing, no peaks between samples
            x=signal.resample_poly(np.sign(x)*np.where(a<=k,a,k+(c-k)*np.tanh((a-k)/(c-k))),1,4,axis=0)
            sp.run(ff+['-loglevel','error','-y','-af',f'alimiter=limit={limit}:level=0,atrim=end_sample={N}','-c:a','pcm_s24le',str(out)],input=x.astype('<f4').tobytes(),check=True)
        else:sp.run(ff+['-loglevel','error','-y','-af',f'volume={gain}dB,alimiter=limit={limit}:level=0,atrim=end_sample={N}','-c:a','pcm_s24le',str(out)],input=raw,check=True)
        m=sp.run(['ffmpeg','-hide_banner','-i',str(out),'-af','loudnorm=I=-14.8:TP=-1.3:print_format=json','-f','null','-'],stderr=sp.PIPE,check=True)
        err=-14.8-float(json.loads(re.findall(r'\{[^{}]*\}',m.stderr.decode())[-1])['input_i'])
        if abs(err)<.15:break
        gain+=err
    bdir=root/'v11'/'buses'/name;bdir.mkdir(parents=True,exist_ok=True)
    for k,v in {**buses,'rooms':rooms}.items():
        sp.run(ff+['-loglevel','error','-y','-af',f'volume={gain}dB','-c:a','pcm_s24le',str(bdir/f'{k}.wav')],input=v.astype('<f4').tobytes(),check=True)
    (root/f'score-v11-{name}-cues.json').write_text(json.dumps(dict(plan=name,gain_db=round(gain,2),events=ev),ensure_ascii=False,indent=1,default=float))
    print(out.name,f'gain {gain:+.1f} dB')

def build(name):
    P=PLANS[name]; ev=[]
    motif=np.zeros((N,2));qin=np.zeros_like(motif)
    for t,nm,semi,db,pan in P['motif']+P['later']+P['coda']:
        put(motif,t+P['lag'] if t<title else t,zn(nm,semi),db,pan,tail=.12);ev.append(('note',nm,semi,round(t,3),db))
    # guqin: the clip's last low note (D2 at 25.72 s, rings to the end) as the opening and as the low note after the title
    low_qin=tune(take(QIN,25.66,25.80,4.8),4)                                     # D2 -> F#2
    put(qin,P['qin_open'][0],low_qin,P['qin_open'][1],-.05,tail=1.2)
    tq=np.zeros_like(qin);put(tq,P['qin_tail'][0],low_qin,P['qin_tail'][1],.05,tail=1.0)
    qin+=low(tq,P['qin_tail_lp']) if P.get('qin_tail_lp') else tq                # the note after the title stays dark, as in Opus
    # one held bass note: F#1 with a faint octave, nothing between 60 and 250 Hz
    drone=(sine(46.25)+amp(-20)*sine(92.5,1.1))*env(P['drone'])
    D=P['drop'];k=np.clip((T-D['t'])/1.0,0,1);f=D['f1']+(D['f0']-D['f1'])*np.exp(-4*k)
    drop=np.where(T>=D['t'],np.sin(2*np.pi*np.cumsum(f)/rate)*np.exp(-np.maximum(T-D['t'],0)/D['decay'])*np.minimum(1,(T-D['t'])/.012),0)
    drone+=(amp(D['db'])*drop)[:,None]*np.ones((1,2))
    # sheng bed: its steady first chord, looped, slowly brighter
    S=P['sheng'];bed=loop(tune(SH,S['semi']),S['a']*2**(-S['semi']/12),S['b']*2**(-S['semi']/12),S['start'],title+.05,.9,7)
    bed=high(bed,S['hp']);w=np.clip((T-S['bright'][0])/(S['bright'][1]-S['bright'][0]),0,1)[:,None]
    sheng=(low(bed,2600)*(1-w)+bed*w)*env(S['env'])
    # guzheng: zheng1 from its second, denser half
    zheng=np.zeros((N,2))
    for Z in P['zheng']:
        z=np.zeros((N,2));i=round(Z['at']*rate);seg_=ZH[round(Z['src']*rate):];n=min(N-i,len(seg_));z[i:i+n]=seg_[:n]
        zheng+=high(z,Z['hp'])*env(Z['env'])
    R=P['rev']
    buses=dict(motif=motif,qin=qin,drone=drone,sheng=sheng,zheng=zheng)
    rooms=stereo_room(motif,*R['motif'],11)+stereo_room(sheng,*R['sheng'],12)+stereo_room(zheng,*R['zheng'],13)+stereo_room(qin,*R['qin'],14)
    finish(name,buses,rooms,ev)


# ---- K plans: the same opening, then a kung fu groove on the film's beat grid (bianzhong, opera percussion, pipa) ----
quarter=12.4/24; beat0=5.8/24
def beat(n):                                     # the V6 grid: 116.1 BPM, 124 BPM from beat 30, 137 BPM from 34; title = beat 39
    if n<30:return beat0+n*quarter
    if n<34:return (378+(n-30)*11.6)/24
    return (424.4+(n-34)*10.52)/24
def wsola(x,r):
    raw=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ac','2','-ar',str(rate),'-i','pipe:0','-af',f'atempo={r:.6f}','-f','f32le','-'],
                        input=np.ascontiguousarray(x,dtype='<f4').tobytes())
    return np.frombuffer(raw,'<f4').reshape(-1,2)
def seg(x,a,b,r=1.0,pad=.1):
    """x[a..b] played at speed r; the stretcher gets pad s on both sides so its start-up stays outside"""
    s0=max(0.,a-pad);y=x[round(s0*rate):round((b+pad)*rate)]
    if abs(r-1)>1e-4:y=wsola(y,r)
    lead=(a-s0)/r;return y[round(lead*rate):round((lead+(b-a)/r)*rate)].copy()
def lay(bus,t,x,db=0,pan=0,fade=.008):
    y=x.copy();f=max(1,round(fade*rate));y[:f]*=np.linspace(0,1,f)[:,None];y[-f:]*=np.linspace(1,0,f)[:,None]
    i=round(t*rate);n=min(len(bus)-i,len(y))
    if n>0:bus[i:i+n]+=y[:n]*amp(db)*np.sqrt([1-pan,1+pan])

KPLANS={
 'K1':dict(
    # bell3 at 22.84 s is a C bell (partials C3 ... C6, minor-third Eb); semitones from C5: E4 -8, G#4 -4, B4 -1, E5 +4, F#5 +6
    bells=[(0.25,-8,-14,0,3.0),(c1+.02,6,-12,.15,2.2),(c2+.02,-1,-13,-.15,2.2),(c3+.02,-4,-14,.1,2.6),
           (beat(14),4,-21,.2,2.0),(beat(18),6,-20,-.2,2.0),(beat(22),-1,-19,.15,2.0),(beat(26),-4,-18,-.15,2.0),
           (beat(30),4,-15,.1,1.9),(beat(34),-8,-15,0,1.5),(title,-8,-11,0,4.0),(title,4,-17,.2,3.5),(22.45,4,-23,-.1,1.6)],
    # luogu1 is 116.9 BPM: its bars from 8.09 s (big gong on 1) put onto our bars from beat 10 (every downbeat is a cut)
    luogu=[(7.30,18.37,(18.37-8.09)/(15.75-5.408),5.408-(8.09-7.30)/((18.37-8.09)/(15.75-5.408))),
           (18.37,20.42,2.05/(beat(34)-beat(30)),beat(30))],
    luogu_env=[(4.5,-34),(5.4,-19),(9.5,-15),(15.75,-12),(17.6,-11),(17.68,-90)],
    heavy=[(beat(34),22.47,-7),(beat(35),22.99,-6),(beat(36),23.50,-5)],
    roll=dict(a=24.52,b=25.72,r=1.17,t=beat(36.5),env=[(18.7,-16),(19.8,-7),(19.86,-7),(19.875,-90)]),
    final=dict(src=28.50,len=2.3,db=-3),
    drums=dict(large=[(14,-12),(18,-11),(22,-11),(26,-10),(30,-9),(31,-13),(32,-12),(33,-11)],deep=[(18,-14),(26,-13),(30,-11),(34,-9),(35,-9),(36,-8)],
               title_deep=-6),
    pipa=dict(a=6.0,b=12.0,at=beat(18),env=[(9.4,-60),(9.9,-23),(13,-20),(15.5,-17),(15.75,-60)],hp=150),
    sheng=dict(a=1.5,b=6.7,semi=1,start=4.4,env=[(4.4,-60),(5.4,-34),(9.5,-25),(15.7,-19),(19.2,-14),(19.86,-13),(19.875,-90)],hp=170,bright=(8,18)),
    drone=[(0,-90),(1.5,-64),(2.4,-41),(6.6,-31),(13.2,-23),(19.8,-16),(19.86,-16),(19.93,-38),(21.2,-48),(24,-60)],
    rev=dict(bells=(1.6,.30),perc=(.6,.10),pipa=(.8,.15),sheng=(1.3,.22))),
}

# K2: no bell pitched on the tonic (the bell's minor-third partial made E sound minor); guqin low E opens and closes;
# quieter opening bells, louder middle groove with its lows thinned (the tanggu carries the low end)
KPLANS['K2']=dict(KPLANS['K1'],
    bells=[(c1+.02,6,-16,.15,2.2),(c2+.02,-1,-17,-.15,2.2),(c3+.02,-4,-18,.1,2.6),
           (beat(14),1,-21,.2,2.0),(beat(18),-4,-20,-.2,2.0),(beat(22),1,-19,.15,2.0),(beat(26),-4,-18,-.15,2.0),
           (beat(30),1,-15,.1,1.9),(beat(34),-4,-15,0,1.5),(title,-4,-12,0,4.0),(title,1,-18,.2,3.5)],
    qin=[(0.25,-21),(title,-14)], luogu_hp=110,
    luogu_env=[(4.5,-30),(5.4,-16),(9.5,-13),(15.75,-11),(17.6,-10),(17.68,-90)],
    drums=dict(KPLANS['K1']['drums'],large=[(b,db+1) for b,db in KPLANS['K1']['drums']['large']]),
    sheng=dict(KPLANS['K1']['sheng'],env=[(4.4,-60),(5.4,-32),(9.5,-23),(15.7,-17),(19.2,-13),(19.86,-12),(19.875,-90)]))

# K3: B instead of C# on the strong beats (C# is the 6th); groove, drums, pipa and the final roll louder so the
# middle third sits well above the opening
KPLANS['K3']=dict(KPLANS['K2'],
    bells=[(c1+.02,6,-16,.15,2.2),(c2+.02,-1,-17,-.15,2.2),(c3+.02,-4,-18,.1,2.6),
           (beat(14),-1,-21,.2,2.0),(beat(18),-4,-20,-.2,2.0),(beat(22),-1,-19,.15,2.0),(beat(26),-4,-18,-.15,2.0),
           (beat(30),-1,-15,.1,1.9),(beat(34),-4,-15,0,1.5),(title,-4,-12,0,4.0),(title,-1,-18,.2,3.5)],
    luogu_env=[(4.5,-30),(5.4,-15),(9.5,-11),(15.75,-9),(17.6,-8),(17.68,-90)],
    heavy=[(beat(34),22.47,-5),(beat(35),22.99,-4),(beat(36),23.50,-3)],
    roll=dict(KPLANS['K1']['roll'],env=[(18.7,-12),(19.8,-4),(19.86,-4),(19.875,-90)]),
    drums=dict(large=[(14,-9),(18,-8),(22,-8),(26,-7),(30,-6),(31,-10),(32,-9),(33,-8)],
               deep=[(18,-12),(26,-11),(30,-9),(34,-7),(35,-7),(36,-6)],title_deep=-6),
    pipa=dict(KPLANS['K1']['pipa'],env=[(9.4,-60),(9.9,-21),(13,-18),(15.5,-15),(15.75,-60)]),
    sheng=dict(KPLANS['K1']['sheng'],env=[(4.4,-60),(5.4,-32),(9.5,-21),(15.7,-15),(19.2,-12),(19.86,-11),(19.875,-90)]))

# K4: opening bells 4 dB down; the groove and pipa fill the middle (+6 dB) and the tanggu accents step back (-2 dB)
KPLANS['K4']=dict(KPLANS['K3'],
    bells=[(c1+.02,6,-20,.15,2.2),(c2+.02,-1,-21,-.15,2.2),(c3+.02,-4,-22,.1,2.6)]+KPLANS['K3']['bells'][3:],
    luogu_env=[(4.5,-28),(5.4,-10),(9.5,-5),(15.75,-3),(17.6,-2),(17.68,-90)],
    drums=dict(large=[(b,db-2) for b,db in KPLANS['K3']['drums']['large']],deep=[(b,db-2) for b,db in KPLANS['K3']['drums']['deep']],title_deep=-6),
    pipa=dict(KPLANS['K1']['pipa'],env=[(9.4,-60),(9.9,-15),(13,-12),(15.5,-9),(15.75,-60)]))

# K5: each motif bell shorter and drier so the next one stands out; the roll stops a sixteenth before the title,
# a breath before the last stroke (as the opera band does before the final "cang")
KPLANS['K5']=dict(KPLANS['K4'],
    bells=[(c1+.02,6,-19,.15,1.4),(c2+.02,-1,-18,-.15,1.4),(c3+.02,-4,-18,.1,1.8)]+KPLANS['K4']['bells'][3:],
    roll=dict(KPLANS['K1']['roll'],b=25.64,env=[(18.7,-12),(19.7,-4),(19.74,-4),(19.75,-90)]),
    rev=dict(KPLANS['K1']['rev'],bells=(1.2,.22)))

# K6: the first two motif bells mostly gone before the next strike, so each of the three stands out; softer guqin under them
KPLANS['K6']=dict(KPLANS['K5'],
    bells=[(c1+.02,6,-19,.15,.95),(c2+.02,-1,-16,-.15,.95),(c3+.02,-4,-16,.1,1.8)]+KPLANS['K5']['bells'][3:],
    qin=[(0.25,-25),(title,-14)])

# K7v / K7e: an "ah" doubling the three motif bells (as the vocal chop does in Opus), one distant "ah" under the opening,
# and one on each of two groove downbeats (beats 18 and 26). Notes picked within 4 semitones of the target so the vowel
# keeps its colour. (t, take, onset in take, length, semitones, dB, pan)
_m=[c1+.02,c2+.02,c3+.02]
KPLANS['K7v']=dict(KPLANS['K6'],extra=[
    (0.30,'voice2',9.08,2.0,0,-27,-.1),
    (_m[0],'voice2',6.27,.80,4,-18,.15),(_m[1],'voice2',12.12,.85,0,-17,-.15),(_m[2],'voice2',2.14,1.6,-1,-17,.1),
    (beat(18),'voice2',8.03,1.0,0,-19,-.2),(beat(26),'voice1',13.19,1.0,2,-19,.2)])
KPLANS['K7e']=dict(KPLANS['K6'],extra=[
    (0.30,'erhu1',12.90,1.8,0,-26,-.1),
    (_m[0],'erhu1',15.07,.80,2,-18,.15),(_m[1],'erhu1',12.90,.85,0,-17,-.15),(_m[2],'erhu1',2.41,1.6,1,-17,.1),
    (beat(18),'erhu1',20.41,1.0,-1,-19,-.2),(beat(26),'erhu1',8.37,1.0,0,-19,.2)])

# K8v / K8e: the motif bells 2 dB down and the "ah" 1 dB up (voice just above the bells, as in Opus), distant opening
# "ah" 2 dB down, so the opening is no louder than K6
_b8=[(c1+.02,6,-21,.15,.95),(c2+.02,-1,-20,-.15,.95),(c3+.02,-4,-20,.1,1.8)]+KPLANS['K6']['bells'][3:]
def _shift(ex,first,motif):return [(t,st,src,ln,se,db+(first if i==0 else motif if i<4 else 0),pan) for i,(t,st,src,ln,se,db,pan) in enumerate(ex)]
KPLANS['K8v']=dict(KPLANS['K7v'],bells=_b8,extra=_shift(KPLANS['K7v']['extra'],-2,1))
KPLANS['K8e']=dict(KPLANS['K7e'],bells=_b8,extra=_shift(KPLANS['K7e']['extra'],-2,0))

# K9v: the "ah" chopped like Opus's vocal chop (cut in just before its peak), so it speaks with the bell, not 0.4 s later
KPLANS['K9v']=dict(KPLANS['K8v'],extra_chop=True)

# K10j: Peking opera voice instead of the plain "ah", used the way the opera itself uses it: a held call before the bells
# (jiao ban), two falling phrases over the gong-and-drum downbeats, and a long held note over the roll that ends on the
# title stroke (the liang xiang). Shifts put the held notes / phrase endings on E pentatonic (C#5, E4, B3).
KPLANS['K10j']=dict(KPLANS['K6'],extra=[
    (0.30,'jingju2',0.06,2.4,-.25,-21,-.1),            # held C#5 call, 97% of it on E pentatonic
    (beat(18),'jingju2',4.01,2.6,2,-19,.15),           # F5 -> D4 fall, shifted to end on E4
    (beat(26),'jingju1',4.98,2.4,0,-19,-.15),          # C5 -> B3 fall, ends on B3
    (beat(34),'jingju1',17.06,title-beat(34),1,-19,.1)])  # held note ~C5 -> C#5, cut by the title stroke

# K11j: the call ends before the first bell (it masked it: +7 dB instead of +23); the two falling phrases 5 dB up so they
# clear the groove; the held note before the title 2 dB up
KPLANS['K11j']=dict(KPLANS['K10j'],extra=[
    (0.30,'jingju2',0.06,1.75,-.25,-21,-.1),
    (beat(18),'jingju2',4.01,2.6,2,-14,.15),
    (beat(26),'jingju1',4.98,2.4,0,-14,-.15),
    (beat(34),'jingju1',17.06,title-beat(34),1,-17,.1)])

# K12j: the second falling phrase sat 8.7 dB under the mix in the voice band (0.7-3.5 kHz); 4 dB up
KPLANS['K12j']=dict(KPLANS['K11j'],extra=[e if e[0]!=beat(26) else e[:5]+(-10,)+e[6:] for e in KPLANS['K11j']['extra']])

# K13k / K13y: the same four places as the Peking opera version (call, two downbeats, held note cut by the title),
# sung in Kunqu and in Yue opera. Shifts within 2 semitones, chosen so the phrase lands on E pentatonic.
KPLANS['K13k']=dict(KPLANS['K12j'],extra_hp=220,extra=[
    (0.30,'kunqu1',0.13,1.75,-2,-19,-.1),               # phrase 1 opening, 60% on key at -2
    (beat(18),'kunqu1',8.13,2.6,.75,-11,.15),           # phrase 2, ends on E4
    (beat(26),'kunqu1',16.13,2.4,.75,-11,-.15),         # phrase 3, 65% on key
    (beat(34),'kunqu1',3.0,title-beat(34),-2,-14,.1)])  # phrase 1, held middle part
KPLANS['K13y']=dict(KPLANS['K12j'],extra=[
    (0.30,'yueju1',0.12,1.75,-1,-19,-.1),               # phrase 1 opening (open vowel)
    (beat(18),'yueju1',4.64,2.6,.75,-11,.15),           # phrase 2, ends on F#4
    (beat(26),'yueju1',21.61,2.4,1,-11,-.15),           # phrase 6, ends on F#4
    (beat(34),'yueju1',17.08,title-beat(34),-1,-14,.1)])

# K14k: Kunqu 2 dB down on the falls and 1.5 dB on the held note, to sit like the Peking opera version (about -3 dB in the
# voice band). K14y: Yue phrases 2 and 6 are low and dark (D4-B4) and vanished under the groove (-11 / -14 dB); use the
# brighter phrases 3 and 4 (A4-D5) instead.
KPLANS['K14k']=dict(KPLANS['K13k'],extra=[e if i==0 else e[:5]+(e[5]-(1.5 if i==3 else 2),)+e[6:] for i,e in enumerate(KPLANS['K13k']['extra'])])
KPLANS['K14y']=dict(KPLANS['K13y'],extra=[
    (0.30,'yueju1',0.12,1.75,-1,-19,-.1),
    (beat(18),'yueju1',8.61,2.6,-1,-12,.15),            # phrase 3, ends on C#5
    (beat(26),'yueju1',13.12,2.4,-1,-12,-.15),          # phrase 4, ends on G#4
    (beat(34),'yueju1',17.08,title-beat(34),-1,-14,.1)])

# K15y: Yue phrase 4 still sat 8.4 dB under the mix in the voice band; 5 dB up
KPLANS['K15y']=dict(KPLANS['K14y'],extra=[e if e[0]!=beat(26) else e[:5]+(-7,)+e[6:] for e in KPLANS['K14y']['extra']])

# K16y: K15y's phrase 4 at -7 dB made 13.5-16.5 s the loudest stretch of the film; -9 dB keeps the build peaking at the title
KPLANS['K16y']=dict(KPLANS['K15y'],extra=[e if e[0]!=beat(26) else e[:5]+(-9,)+e[6:] for e in KPLANS['K15y']['extra']])

# K17: the Peking opera version with what V6 and the references share: a pulse that starts with the first cut and speeds
# up with the picture (every 2 beats -> every beat "lub-dub" -> 8ths at 124 BPM -> 16ths into the title), hits on the
# half-beat cuts of the climax, and a hard stop: 0.28 s after the title stroke everything (reverb too) is cut; after
# about a second of silence one low bell, the guqin and a sub drop come back softly (as Opus returns at +1.3 s).
KPLANS['K17']=dict(KPLANS['K12j'],
    heart=[(4,14,2,-24,-20,False),(14,30,1,-19,-14,True),(30,34,.5,-13,-12,False),(34,36.5,.5,-11,-10,False),(36.5,38.75,.25,-10,-7,False)],
    drums=dict(KPLANS['K12j']['drums'],large=KPLANS['K12j']['drums']['large']+[(34.5,-10),(35.5,-10)]),
    choke=.28,
    after=[(title+1.335,'drop',0,-16,0),(title+1.335,'bell',-4,-19,0),(title+1.335,'qin',0,-20,0),(22.45,'bell',-1,-25,.1)])

# K18: K17, but the tails after the stop fall to -40 dB instead of digital silence (Opus leaves about -46 LUFS, Fable -37)
KPLANS['K18']=dict(KPLANS['K17'],choke_floor_db=-40)

# K19: the 16th-note pulse stops an eighth before the title (it filled the breath before the last stroke: +6 dB instead of +10)
KPLANS['K19']=dict(KPLANS['K18'],heart=KPLANS['K17']['heart'][:-1]+[(36.5,38.5,.25,-10,-7,False)])

# K20: each pulse cut to 0.22 s (the 0.6 s thumps rang through the breath before the title: -14.7 dB there)
KPLANS['K20']=dict(KPLANS['K19'],heart_len=.22)

# K21: what V6 and the two references share, measured in v11/arc.py, done with the opera band itself instead of the K17-K20
# pulse layer. (1) The beat itself gets denser as the picture speeds up: tanggu every bar -> every 2 beats (18) -> every beat (26),
# small tanggu eighths from 26, sixteenths from 32, gong and choked cymbals on every cut from 34 (ji ji feng), clapper-drum roll
# into the title. (2) It gets brighter and louder right up to the title (pipa tremolo on B and F#, the roll). (3) On the title
# everything playing stops within 24 ms under one dark stroke (drum, damped gong, guqin) that is left to ring: no gate, nothing after.
_k=KPLANS['K12j'];_q=lambda a,b,st:np.arange(a,b-1e-9,st)
_seq=([(b,'xts' if b%1==0 else 'xtw',np.interp(b,[26,30],[-14,-12]),.12,None) for b in _q(26,30,.5)]+
      [(b,'xts' if b%1==0 else 'xtw',np.interp(b,[30,34],[-13,-11]),.12,None) for b in _q(30,34,.5)]+
      [(b,'s16',np.interp(b,[32,34],[-18,-14]),-.12,.115) for b in _q(32.25,34,.5)]+
      [(b,'xts' if b%1==0 else 'xtw',np.interp(b,[34,39],[-19,-15]),.12,.21) for b in _q(34,39,.5)]+
      [(b,'s16',np.interp(b,[34,39],[-15,-9]),-.12,.105) for b in _q(34.25,39,.5)]+
      [(b,'cang',db,0,.42) for b,db in [(34,-8.5),(35,-7.5),(36,-6.5),(37,-5.5),(38,-4.5)]]+
      [(b,'cai',np.interp(b,[34.5,38.5],[-13,-7]),(-.25,.25)[int(b)%2],.2) for b in _q(34.5,39,1)])
KPLANS['K21']=dict(_k,
    bells=[b for b in _k['bells'] if b[0]!=title],qin=[(0.25,-25)],heavy=[],roll=None,final=None,
    drums=dict(large=_k['drums']['large']+[(20,-14),(24,-13),(27,-13),(28,-12),(29,-12),(34,-16.5),(35,-15.5),(36,-14.5),(37,-13.5),(38,-13)],
               short=[(34.5,-18),(35.5,-17.5),(36.5,-17),(37.5,-16.5),(38.5,-10)],
               deep=_k['drums']['deep'][:3]+[(34,-13),(35,-13),(36,-13),(37,-13),(38,-13)],deep_len=.7,title_deep=None),
    seq=[(20,'gong',-5,0,None)]+_seq,   # frame 254 (beat 20) shows a gong being struck: the band's own big gong on it
    lead=dict(a=7.27,b=8.06,hit=8.09,env=[(18.9,-16),(19.4,-8),(19.87,-3)]),
    pipa2=dict(a=14.30,b=18.80,at=beat(30)-.05,hp=200,env=[(15.7,-60),(15.9,-26),(17.68,-17),(19.2,-10),(19.87,-7)]),
    drone_pulse=dict(depth=6,start=10),drone=[(0,-90),(1.5,-64),(2.4,-41),(6.6,-31),(13.2,-22),(17.68,-15),(19.8,-12),(19.875,-12),(24,-12)],
    extra=[e for e in _k['extra'] if e[0]!=beat(34)]+[(beat(34),'jingju1',17.06,title-beat(34)+.45,1,-17,.1)],   # the held note runs into the stroke
    stop=dict(fade=.024,room=.25),
    hit=dict(src=28.50,len=2.3,db=-2,x2=900,lo=.5,mid=.12,hi=.06,deep=-5,large=-5,qin=-16,room=(.66,.3)),clip=(.46,.66),limit=.70)

# K22: the last six seconds re-arranged. The user found a dense scratchy sound in K21 uncomfortable: it was the pipa tremolo (12 strokes
# a second) with the choked cymbals and the fast clapper strokes, and all three are gone. Next to the first score K21 also lacked pitched
# lift: its build was percussion only and ended in a thud. So the first score's own orchestra (E major, rising register, already on this
# grid) comes in under the last bars; drums alone carry the quickening (tanggu on every cut, a deep roll into the title); the bell motif
# of the opening returns twice as fast; a guzheng run leads into the fast cuts and into the title; the voice steps up from C#5 to E5 and
# is cut by the stroke. On the title everything stops under drum, gong and guqin, and the hall is left to ring.
_k21=KPLANS['K21'];_d=_k['drums']
KPLANS['K22']=dict(_k21,pipa2=None,lead=None,luogu_eq=(2900,-3.5,1.0),
    seq=[(20,'gong',-5,0,None)]+
        [(b,'xts' if b%1==0 else 'xtw',np.interp(b,[26,30],[-13,-11]),.12,None) for b in _q(26,30,.5)]+
        [(b,'xtw',np.interp(b,[30,34],[-11,-9]),.12,None) for b in _q(30.5,34,1)]+
        [(b,'xds',np.interp(b,[34,38.5],[-13,-10]),.12,.21) for b in _q(34,38.75,.5)]+      # small tanggu on every cut, all strokes strong
        [(34,'cangd',-11.5,0,.32),(36,'cangd',-10.5,0,.32),(38,'cangd',-10,0,.32)],   # (a small gong on the half-beats was tried: its rising pitch clashed with the orchestra)
    drums=dict(large=[(10,-16),(12,-15),(16,-14)]+_d['large']+[(20,-14),(24,-13),(27,-13),(28,-12),(29,-12),(34,-10),(35,-9.5),(36,-9),(37,-8.5),(38,-8)],
               short=[(34.5,-11),(35.5,-10.5),(36.5,-10),(37.5,-9.5),(38.5,-9)],human=True,      # the half-beat cuts get a stroke as strong as the beats
               deep=_d['deep'][:3]+[(34,-10),(35,-10),(36,-10),(37,-10),(38,-10)],deep_len=.7,title_deep=None,roll=[(32,34,-24,-13),(37.5,38.97,-20,-9)],roll_hp=70),
    # the opening motif (F#5 B4 G#4) comes back twice: softly as the band enters (beats 10 12 14), and twice as fast on the three cuts
    # after the on-screen drum stroke (beats 30 31 32). No bells under the orchestra's last bars: they rubbed against it.
    bells=[b for b in _k21['bells'] if b[0]<beat(9)]+[(beat(10),6,-21,.15,1.6),(beat(12),-1,-21,-.15,1.6),(beat(14),-4,-20,.1,2.0),(beat(16),-1,-21,-.1,1.6)]+
          [b for b in _k21['bells'] if beat(17)<b[0]<beat(29)]+[(beat(30)-.02,6,-14.5,.15,.8),(beat(31)-.02,-1,-14.5,-.15,.8),(beat(32)-.02,-4,-13.5,.1,1.2)],
    orch=dict(path='v10-analysis/stems/orch.wav',lp=7000,bass=(120,3),eq=(280,-3,.9),width=.75,       # it swells in from beat 22, so its last bars are prepared
              env=[(11.5,-60),(11.7,-12),(13.7,-7),(15.0,-4),(15.75,-1),(17.6,1.5),(17.68,3.5),(19.875,4.5)]),
    sweeps=[(beat(18),19.45,20.15,-2.23,-13,.2),(beat(30),19.45,20.15,-2.23,-8,-.2)],   # a guzheng run into the voice's entry and into the on-screen drum stroke
    sheng=dict(_k21['sheng'],env=[(4.4,-60),(5.4,-26),(9.5,-19),(15.7,-15),(17.68,-17),(19.86,-20),(19.875,-90)]),
    pipa=dict(_k['pipa'],env=[(9.4,-60),(9.9,-17),(13,-15),(15.5,-15),(15.75,-60)],eq=(2500,-3,1.0)),   # the plucked figure stays under the voice
    pump=dict(on=('orch','sheng','drone'),depth=2,tau=.06,**{'from':34,'to':38.5}),
    breath=[(15.50,0),(15.58,-5),(15.73,-5),(15.75,0)],glue=[(5.0,-60),(5.4,-5),(17.5,-5),(17.68,0),(19.875,0)],
    extra=[e for e in _k['extra'] if e[0] not in (beat(26),beat(34))]+
          [(beat(26),'jingju1',4.98,2.4,0,-12,-.15),
           (beat(34),'jingju1',19.30,beat(36.5)-beat(34)+.25,1,-17.5,.1,.08),          # C#5 held ...
           (beat(36.5)-.05,'jingju1',13.15,title-beat(36.5)+.5,2,-16,.1,.12)],         # ... stepping up to E5, which runs into the stroke
    extra_eq=(3000,-5,1.2),stop=dict(fade=.024,room=.15),
    hit=dict(src=28.50,len=2.3,db=-4,natural=True,deep=0,large=-9,qin=-15,harm=-20,eq=(240,-5,.8),room=(.66,.37)))   # the weight comes from the drum's own E1; a synthetic sub under it beat against the drum

# K23: K22 with the first score's kind of opening. The user praised four things in the first score (2026-11-30, relayed by the edit
# session; it is one candidate among several, not a target): its light, brisk opening fits the opening shot, its drum strokes land on the
# picture, it builds, and it ends well. Measured in its
# stems: before the first cut it is a plucked guqin figure with taps on the beat (the orchestra is 40 dB down there), and from the first cut
# on a drum falls on every cut. So here: the same guqin figure a tone higher (our key is E), then doubling the bell motif two octaves below;
# a soft small-drum tap on the beats; the tanggu on every cut from the first one.
_k22=KPLANS['K22'];_d22=_k22['drums']
KPLANS['K23']=dict(_k22,
    picks=[(0,0,0,-17,.12),(1,2,2,-17.5,-.12),(1.33,0,4,-21,.12),(2,3,2,-18,-.12),             # A3 E4 C#4 E3: the first score's G3 D4 B3 D3, a tone up
           (4,0,-3,-15,.1),(6,3,-3,-16,-.1),(8,1,-1,-17,.1)],                                 # F#3 B2 G#3 under the bells' F#5 B4 G#4
    seq=[(b,'xdw',db,-.1,None) for b,db in [(0,-20),(1,-20),(3,-19),(5,-19),(7,-19),(9,-18)]]+_k22['seq'],
    drums=dict(_d22,large=[(4,-10),(6,-11),(8,-14),(10,-9),(12,-13),(14,-9),(16,-12)]+[x for x in _d22['large'] if x[0] not in (10,12,14,16)],
               deep=[(4,-15)]+_d22['deep']),
    # the entry of the band (5.4-9.5 s) was 5-6 dB under the first score's level there: groove, sheng and tanggu come up
    luogu_env=[(4.5,-28),(5.4,-8),(9.5,-4),(15.75,-3),(17.6,-2),(17.68,-90)],
    sheng=dict(_k22['sheng'],env=[(4.4,-60),(5.4,-23),(9.5,-17),(15.7,-15),(17.68,-17),(19.86,-20),(19.875,-90)]),
    # the three strokes seen in the picture, as the first score treats them: near-silence for the quarter second before the drumstick lands
    # (frame 378: the first score drops to -41 dBFS there), so the voice phrase ends earlier and nothing leads in; a bright gong on the iron sparks (frame 413)
    breath=[(15.42,0),(15.50,-20),(15.73,-20),(15.75,0)],sweeps=[_k22['sweeps'][0]],
    extra=[(e[:3]+(1.8,)+e[4:] if e[0]==beat(26) else e) for e in _k22['extra']])
KPLANS['K23']['seq']=KPLANS['K23']['seq']+[(33,'cang',-8,0,.45)]
KPLANS['K23']['drums']=dict(KPLANS['K23']['drums'],roll=[(33.2,34,-22,-13),(37.5,38.97,-20,-9)])

_QV=-1.14     # qya3 is 14 cents sharp of B-flat; this puts it on A (A-gong pentatonic = E as zhi)
# K24: back to the Peking-opera version (K12j), with nothing foreign to it. The user found K23 "too mixed; noisy and messy; it lost its
# original flavour" (2026-12-01), so the orchestra, the guqin plucks, the guzheng runs, the extra taps and the shared hall are gone. What is
# kept from K21-K23 either takes something away or belongs to the opera band: the big gong on the gong shot, the tanggu on the cuts, a breath
# before the on-screen drum stroke, one gong on the iron sparks, the bell motif coming back twice as fast, ji ji feng on the fast cuts played
# as gong / small gong (no cymbal chatter, no pipa tremolo), a short clapper-drum roll into the last stroke, and the stop on the title.
KPLANS['K24']=dict(_k,
    bells=[b for b in _k['bells'] if b[0]<beat(29)]+[(beat(30)-.02,6,-14.5,.15,.8),(beat(31)-.02,-1,-14.5,-.15,.8),(beat(32)-.02,-4,-13.5,.1,1.2)],
    qin=[(0.25,-25)],heavy=[],roll=None,final=None,
    seq=[(20,'gong',-5,0,None),(33,'cangm',-8,0,.45)]+
        [(b,'xds' if b%1==0 else 'xdw',np.interp(b,[26,29.5],[-17,-14]),.12,None) for b in _q(26,29.5,.5)]+     # the pulse doubles, quietly
        [(b,'xdw',np.interp(b,[30,34],[-13,-11]),.12,None) for b in _q(30.5,34,1)]+
        [(b,'cangm',db,0,.42) for b,db in [(34,-8.5),(35,-8),(36,-7.5),(37,-7),(38,-6.5)]]+                      # gong on the beat ...
        [(b,'tai0',np.interp(b,[34.5,38.5],[-13,-10]),(-.2,.2)[int(b)%2],.2) for b in _q(34.5,39,1)],           # ... small gong on the half-beat: every fast cut has its stroke
    lead=dict(a=7.27,b=8.06,hit=8.09,env=[(19.3,-60),(19.45,-12),(19.87,-5)]),                                   # only the last 0.4 s of the roll
    drums=dict(large=_d['large']+[(10,-13),(12,-15),(16,-14),(20,-14),(24,-13),(27,-13),(28,-12),(29,-12),(34,-10),(35,-9.5),(36,-9),(37,-8.5),(38,-8)],
               short=[(34.5,-12),(35.5,-11.5),(36.5,-11),(37.5,-10.5),(38.5,-8)],human=True,
               deep=_d['deep'][:3]+[(34,-11),(36,-11),(38,-11)],deep_len=.7,title_deep=None),
    pipa=dict(_k['pipa'],env=[(9.4,-60),(9.9,-16),(13.2,-15),(13.69,-60)],eq=(2500,-3,1.0)),                   # the plucked figure stays under the voice and ends before the build
    drone_pulse=dict(depth=6,start=10),drone=_k21['drone'],
    breath=[(15.42,0),(15.50,-20),(15.73,-20),(15.75,0)],
    # One singer, one take (qya3: qingyi on open vowels with a jinghu, free rhythm), 1.14 semitones down so its B-flat pentatonic becomes
    # A-gong on E (E F# A B C#). Four pieces of her three gestures: the call (A4 C#5, held B4); the turn of the long melisma (B4 C#5 B4 A4 F#4)
    # over the groove; the climb, begun before the on-screen drum stroke (B4 to C#5) and resumed on it (E5, then F#5 held), which the last
    # stroke cuts off on E.
    extra=[(0.30,'qya3',0.22,1.95,_QV,-21,-.1),
           (beat(18),'qya3',5.60,2.62,_QV,-14,.15,.08),
           (beat(26),'qya3',21.75,1.78,_QV,-14.5,-.1,.08),
           (beat(30),'qya3',24.84,title-beat(30)+.45,_QV,-15.5,.1,.10)],
    extra_eq=(3000,-4,1.2),extra_hp=180,stop=dict(fade=.024,room=.15),
    hit=dict(src=28.50,len=2.3,db=-4,natural=True,deep=0,large=-9,qin=-15,eq=(240,-5,.8),room=(.66,.37)),clip=(.46,.66),limit=.70)

# K25: the voice gets the fiddle the opera gives it, the bells keep to the opening, and less is said at the end. AI listening passes on K24
# (2026-12-01, opinions) found the voice "stitched" and its last held note "static", 5.8-9.5 s "unfinished", and the bells sour against the
# voice. So, in the opera's own order (call, percussion in, guo men, then singing): after the call and the gong-and-drum entry a fiddle (take
# jinghu1, E-flat and 20 cents sharp, +0.80 puts it in E) plays the interlude, up to B5 and down to the tonic E5 on the cut at 8.5 s, and the
# voice answers it. The sung phrase is left to finish its last note. The on-screen drum stroke lands alone: the voice
# answers a quarter of a second later (16.0 s, E5) and steps up to F#5 exactly where the fast cuts begin (17.66 s; beat 34 is 17.68 s), so
# the pitch keeps climbing toward the title and the held note is 2.2 s, not 3.1 s; it is 1.5 dB lower and has 4 dB less around 3.2 kHz (five
# of seven listening passes called the long note synthetic, shrill or harsh). Letting her go at 17.7 s was tried: the last bar lost 8-10 dB
# in 1-4 kHz and got darker toward the title (every reference gets brighter there), and a direct comparison of the endings heard the energy sag. The bells now sound only on the first three cuts, where nothing else is pitched: the take's
# bell carries a partial a minor third above its strike tone and one 150 cents below it, so under the fiddle and the voice it put D against
# D# and quarter-tones against their notes; the downbeats it marked keep their tanggu and gong. The bell motif's return at 15.7-16.7 s (it
# crowded the voice) is out, the clapper roll before the first gong is cut to a short pickup, and the quiet eighths start with the three quick
# cuts at 13.2-13.7 s.
# Tried and dropped: the fiddle holding B5 over the fast cuts (heard as shrill and crowding the voice); bells with a struck decay, no sheng,
# or with the hum and the two partials filtered off (the listener heard no gain or no difference; all three are part of the version the user liked).
_k24=KPLANS['K24'];_FV=.80
KPLANS['K25']=dict(_k24,
    bells=_k24['bells'][:3],
    luogu_env=[(5.05,-60),(5.30,-18),(5.4,-8),(9.5,-5)]+_k24['luogu_env'][3:],     # the groove enters 2 dB up: 5.4-9.5 s was heard as losing momentum
    extra=[_k24['extra'][0],(beat(18),'qya3',5.60,2.95,_QV,-14,.15,.08),_k24['extra'][2],
           (beat(30.5),'qya3',24.26,title-beat(30.5)+.45,_QV,-17,.1,.06,(3200,-4,1.0))],
    # the last bar starts a little lower and climbs further (the level sat flat over the last 1.5 s); the on-screen drum stroke gets 3 dB more low end
    seq=[e for e in _k24['seq'] if not (e[0]>=34 and e[1] in ('cangm','tai0')) and e[1]!='gong']+[(25,'xds',-18,.12,None),(25.5,'xdw',-17.5,.12,None)]+
        [(20,'gongr',-7,0,None),(30,'cangm',-7,0,.45)]+
        [(21,'s16',-9,.1,None)]+        # the go stone is pressed down on the cut at 11.08 s: one dry clapper-drum stroke, like stone on wood
        [(b_,'xds' if b_%2==0 else 'xdw',-20 if b_%2==0 else -24,.1,None) for b_ in range(4,10)]+   # a quiet pulse under the bells: the first three cuts are beats 4, 6, 8
     # the on-screen drum stroke had lost its mids when the voice and bells left it (250 Hz-4 kHz down 4-13 dB): a gong-and-drum stroke with it
        [] +       # the gong struck on screen rings out (the stroke used before was gone 0.3 s after it was hit)
        [(b,'cangm',db,0,.42) for b,db in [(34,-9.5),(35,-8.8),(36,-8),(37,-7.2),(38,-6.5)]]+
        [(b,'tai0',np.interp(b,[34.5,38.5],[-14,-10]),(-.2,.2)[int(b)%2],.2) for b in _q(34.5,39,1)],
    drums=dict(_k24['drums'],large=[(b,-5.5 if b==30 else db+2 if b<18 else db) for b,db in _k24['drums']['large'] if b<34]+[(34,-11),(35,-10.2),(36,-9.5),(37,-8.7),(38,-8)],
               short=[(34.5,-13),(35.5,-12),(36.5,-11),(37.5,-10),(38.5,-8)],
               deep=[(b,-8 if b==30 else db) for b,db in _k24['drums']['deep']]),
    fiddle=[(beat(16)-(5.25-2.90)*2**(-_FV/12),'jinghu1',2.90,3.15,_FV,-20,-.12,.03)],
    fiddle_hp=400,fiddle_lp=6500,fiddle_eq=(3200,-4,1.0),      # heard as raw and scratchy at 2.5-4 kHz, and dry: softened, and further back in the singer's room
    rev=dict(_k24['rev'],fiddle=(1.2,.32),perc=(.7,.13)))

# K26: three listening panels (2026-12-01) agreed on what K25 still lacked. 2-5.4 s: "isolated bell strikes, a legato line against quick craft
# cuts" (3 of 4 video passes) -- measured, the quiet pulse under the bells sat 11 dB below them. So the take's own drum-only opening (its first
# twelve eighths, strong on the beat) now runs under the bells from the first craft shot, growing into the groove, with a soft tanggu on each of
# the three cuts. 11.6 s, where "There's" comes up over the radio telescope: "a rapid ornamental flourish crowds the stark geometry" -- the voice
# now lets go on the cut (on B4, the note the climb at 13.7 s starts from) and the pipa with it, so the section turns there. 15.75-17.66 s: "the
# voice is crowded in the upper mids" -- measured, in 250 Hz-1 kHz, where her E5 and F#5 sit, four layers together were louder than she was:
# that band is taken out of them while she sings.
_k25=KPLANS['K25']
KPLANS['K26']=dict(_k25,
    intro=dict(a=.40,b=3.46,t=beat(4)-.02,t1=beat(10)-.02,env=[(2.20,-60),(2.28,-15),(4.4,-12.5),(5.2,-11),(5.38,-60)]),
    seq=[e for e in _k25['seq'] if not (e[1] in ('xds','xdw') and e[0]<10)],
    drums=dict(_k25['drums'],large=[(4,-17),(6,-16),(8,-15)]+_k25['drums']['large']),
    extra=[_k25['extra'][0],(beat(18),'qya3',5.60,11.70-beat(18),_QV,-14,.15,.08)]+_k25['extra'][2:],
    pipa=dict(_k25['pipa'],env=[(9.4,-60),(9.9,-16),(11.3,-16),(11.75,-60)]),
    carve=[(680,-4,1.1,15.95,title,('seq','perc','sheng','drum'))])
# K26b: K26 with the held bass moving with the words on screen: E under the crafts, A when "There's" comes up (11.625 s), B from the drum
# stroke under "discover" (15.75 s) through the fast cuts, and the title stroke lands on E: a cadence the percussion alone cannot make.
KPLANS['K26b']=dict(KPLANS['K26'],drone_notes=[(279/24,5),(beat(30),7)])

# K27: K26b, and the turn at "There's" made audible. With the voice and the pipa gone at 11.7 s, 12-13.5 s sat 4-5 dB under the first score
# there (measured per half second) and had nothing but drums ("only denser drums, no new melodic or harmonic information", two passes). So
# the sheng swells 5 dB over the new bass (its E-B-F#-G# over A) and gives way as the voice comes back at 13.7 s, and the tanggu marks the
# empty beat between the two cuts (beat 23, 12.1 s). Tried and dropped: ending the sung phrase on the gong at 10.84 s so the go stone lands
# without her (the most repeated single remark, five times); it did not win a blind comparison of 8.5-13.5 s with the picture.
_k26=KPLANS['K26']
KPLANS['K27']=dict(KPLANS['K26b'],
    intro=dict(_k26['intro'],env=[(2.20,-60),(2.28,-21),(3.3,-17),(4.4,-13),(5.2,-11),(5.38,-60)]),   # the eighths ran at 4.8 strokes a second, more than the groove after them: they now start as ghost notes and grow into it
    sheng=dict(_k26['sheng'],env=[(4.4,-60),(5.4,-32),(9.5,-21),(11.6,-19),(12.9,-13),(13.6,-17),(15.7,-15),(19.2,-12),(19.86,-11),(19.875,-90)]),
    drums=dict(_k26['drums'],large=_k26['drums']['large']+[(23,-15)]),
    seq=[(b,k,{25:-14,25.5:-13.5}.get(b,db),pan,ln) if k in ('xds','xdw') else (b,k,db,pan,ln) for b,k,db,pan,ln in _k26['seq']])   # the two quick cuts at 13.17 and 13.42 s struck, not tapped

# single strokes cut from the takes (onset times from v11/strokes.py), each kit at the levels it was played
KIT=dict(      # take, onsets, length, semitones (one value or one per stroke), high-pass
    # the take's drums sit on F3; a semitone down puts them on E3, with the tanggu (E2) and the gong-and-drum strokes (G#2)
    xts=('luogu1',[0.42,0.93,1.44,2.98,3.48],.25,-1),    # small tanggu: the strong eighths of the take's opening
    xtw=('luogu1',[0.67,1.18,1.70,3.23,3.74],.25,-1),    # ... and the weak ones
    s16=('luogu1',[27.09,27.22,27.35,27.48,27.62,27.75,27.88,28.00,28.25],.125,-1,150),   # the take's own sixteenths, their body thinned
    cang=('luogu1',[21.45,22.47,22.99,23.50,24.01],.50,[0,0,1,0,0]),   # big gong with cymbals and drum: C#3 C#3 C3(->C#3) G#2 G#2
    cai=('gong1',[22.41,24.46],.30),                     # choked cymbals
    gong=('luogu1',[14.25],.50),                         # the big gong alone, as on the groove's downbeats
    xds=('luogu1',[0.42,0.93,1.44,2.98,3.48],.25,-1,(0,2000)),   # the small tanggu with its stick click softened
    xdw=('luogu1',[0.67,1.18,1.70,3.23,3.74],.25,-1,(0,2000)),
    cangd=('luogu1',[21.45,22.47,22.99,23.50,24.01],.50,[0,0,1,0,0],(0,3500)),   # gong strokes with the cymbal sizzle taken off
    tai=('luogu1',[10.15,10.66,11.17,11.69,13.22,13.73,15.27,15.80],.20,.57,(0,5000)),   # the groove's small gong, moved from a sharp F5 up to F#5 so it sits in the orchestra's E major
    tai0=('luogu1',[10.15,10.66,11.17,11.69,13.22,13.73,15.27,15.80],.20,0,(0,6000)),    # the same small gong as it sounds in the groove
    cangm=('luogu1',[21.45,22.47,22.99,23.50,24.01],.50,[0,0,1,0,0],(0,6000)),           # gong strokes with only the very top of the cymbals softened
    gongr=('gong2',[7.73],1.6,-.76,(0,6000)))            # a gong stroke left to ring (-20 dB after 0.6 s, -33 dB after 1 s); 258 Hz down to B3
def kit(name,cache):
    stem,times,ln=KIT[name][:3];semi=KIT[name][3] if len(KIT[name])>3 else 0;out=[]
    if stem not in cache:cache[stem]=read(gen/f'{stem}.mp3')
    x=cache[stem]
    for j,t in enumerate(times):
        w=x[round((t-.03)*rate):round((t+.06)*rate)];n=64;sm=semi[j] if isinstance(semi,list) else semi
        rms=np.sqrt((w[:len(w)//n*n].reshape(-1,n,2)**2).mean((1,2)))
        i=round((t-.03)*rate)+max(0,np.where(rms>=.2*rms.max())[0][0]*n-48)
        out.append(tune(x[i:i+round(ln*2**(sm/12)*rate)].copy(),sm))
    ref=max(np.max(np.mean(v[:len(v)//480*480].reshape(-1,480,2)**2,axis=(1,2)))**.5 for v in out)
    f=KIT[name][4] if len(KIT[name])>4 else 0;hp,lp=f if isinstance(f,tuple) else (f,0)
    return [(low(w,lp) if lp else w) for w in [(high(v/ref,hp) if hp else v/ref) for v in out]]

def build_k(name):
    P=KPLANS[name];ev=[];cache={}
    B3=read(gen/'bell3.mp3');LG=read(gen/'luogu1.mp3');PP=read(gen/'pipa1.mp3');V3=read(work/'china-v3/drums.wav')
    bell=take(B3,22.80,22.95,4.0)
    bells=np.zeros((N,2));perc=np.zeros_like(bells);drum=np.zeros_like(bells);pipa=np.zeros_like(bells)
    lq=tune(take(QIN,25.66,25.80,4.8),2)                   # guqin low D2 (25.72 s) up 2 semitones to E2
    for t,db in P.get('qin',[]):put(bells,t,lq,db,0,tail=1.0)
    for t,semi,db,pan,ln in P['bells']:
        put(bells,t,tune(bell,semi)[:round(ln*rate)],db,pan,tail=min(.6,max(.35,ln*.3)));ev.append(('bell',round(t,3),semi,db))
    for a,b,r,t in P['luogu']:lay(perc,t,seg(LG,a,b,r));ev.append(('luogu',a,b,round(r,4),round(t,3)))
    if P.get('luogu_hp'):perc=high(perc,P['luogu_hp'])
    if P.get('luogu_eq'):perc=peak(perc,*P['luogu_eq'])
    perc*=env(P['luogu_env'])
    if P.get('intro'):     # the take's own drum-only opening, stretched so its strong eighths fall on our beats: a light pulse under the first cuts
        I_=P['intro'];x=np.zeros_like(perc);lay(x,I_['t'],seg(LG,I_['a'],I_['b'],(I_['b']-I_['a'])/(I_['t1']-I_['t'])));perc+=x*env(I_['env']);ev.append(('intro',I_['a'],I_['b'],round(I_['t'],3)))
    for t,src,db in P['heavy']:put(perc,t,take(LG,src-.04,src+.06,.42),db,0,tail=.12);ev.append(('heavy',round(t,3),db))
    if P.get('roll'):
        R_=P['roll'];roll=np.zeros_like(perc);lay(roll,R_['t'],seg(LG,R_['a'],R_['b'],R_['r']));perc+=roll*env(R_['env'])
    if P.get('final'):
        F=P['final'];put(perc,title,take(LG,F['src']-.05,F['src']+.06,F['len']),F['db'],0,tail=.8);ev.append(('final',title,F['db']))
    i=int(round(27.862*rate));single=norm(V3[i:i+int(1.8*rate)]);single[:96]*=np.linspace(0,1,96)[:,None]
    large=norm(tune(single,3.73));deep=norm(low(tune(single,-8.2),120))   # v3 tanggu (about C) to E, and E an octave down
    D=P['drums']
    for b,db in D['large']:put(drum,beat(b),large,db,0,tail=.3);ev.append(('tanggu',b,db))
    for j,(b,db) in enumerate(D.get('short',[])):          # fast strokes: no ring into the next; two 'sticks' when human is set
        x=large[:round(.26*rate)]
        if D.get('human'):x=tune(x,(.2,-.15)[j%2]);db=db+(.6,-.6)[j%2]
        put(drum,beat(b),x,db,0,tail=.12);ev.append(('tanggu',b,db))
    if D.get('roll'):      # a deep roll from the same tanggu: strokes closing up from sixteenths to twice that, two sticks, growing
      body=low(large,D.get('roll_lp',900))[:round(.5*rate)]
      if D.get('roll_hp'):body=high(body,D['roll_hp'])
      for n_,(b0,b1,d0,d1) in enumerate(D['roll'] if isinstance(D['roll'],list) else [D['roll']]):
        rng=np.random.default_rng(5+n_);t=beat(b0);t1=beat(b1);j=0
        while t<t1-.03:
            u=(t-beat(b0))/(t1-beat(b0));x=tune(body,(.25,-.2)[j%2]+rng.normal(0,.05))
            put(drum,t+rng.normal(0,.004),x,d0+(d1-d0)*u**1.5+rng.normal(0,.7),(-.15,.15)[j%2],tail=.2);t+=np.interp(u,[0,1],[.115,.058]);j+=1
        ev.append(('roll',b0,b1))
    for b,db in D['deep']:put(drum,beat(b),deep[:round(D['deep_len']*rate)] if D.get('deep_len') else deep,db,0,tail=.4)
    if D.get('title_deep') is not None:put(drum,title,deep,D['title_deep'],0,tail=.8)
    Pp=P['pipa'];lay(pipa,Pp['at'],seg(PP,Pp['a'],Pp['b']));pipa=high(pipa,Pp['hp'])*env(Pp['env'])
    if Pp.get('eq'):pipa=peak(pipa,*Pp['eq'])
    if P.get('pipa2'):     # the take's long tremolo on B and F# (5 and 2 of E), swelling under the last bars
        Q=P['pipa2'];t2=np.zeros_like(pipa);lay(t2,Q['at'],PP[round(Q['a']*rate):round(Q['b']*rate)],fade=.05);pipa=pipa+high(t2,Q['hp'])*env(Q['env'])
    S=P['sheng'];bed=loop(tune(SH,S['semi']),S['a']*2**(-S['semi']/12),S['b']*2**(-S['semi']/12),S['start'],title+.05,.9,7)
    bed=high(bed,S['hp']);w=np.clip((T-S['bright'][0])/(S['bright'][1]-S['bright'][0]),0,1)[:,None]
    sheng=(low(bed,2600)*(1-w)+bed*w)*env(S['env'])
    if P.get('drone_notes'):   # the held bass steps at the film's turns: (time, semitones from E1), 30 ms glides, phase kept continuous
        nd=[(0.,0.)];[nd.extend([(t-.015,nd[-1][1]),(t+.015,st)]) for t,st in P['drone_notes']]
        ph=2*np.pi*np.cumsum(41.20*2**(np.interp(T,*zip(*nd))/12))/rate
        drone=((np.sin(ph)+amp(-20)*np.sin(2*ph+1.1))[:,None]*np.ones((1,2)))*env(P['drone'])
    else:drone=(sine(41.20)+amp(-20)*sine(82.41,1.1))*env(P['drone'])
    if P.get('drone_pulse'):   # the held bass swells on every eighth of our grid, so it quickens with the picture (Opus: 3.3 swells a second, 6 dB deep)
        dp=P['drone_pulse'];bb=np.arange(0,39.01,.5);ph=np.interp(T,[beat(b) for b in bb],np.arange(len(bb)))
        w=np.clip((T-beat(dp['start']))/dp.get('ramp',2.0),0,1)*(T<title)
        drone=drone*(1-(1-amp(-dp['depth']))*w*(.5-.5*np.cos(2*np.pi*ph)))[:,None]
    orch=np.zeros_like(bells);zheng=np.zeros_like(bells)
    if P.get('orch'):      # the first score's orchestra bus: already on this beat grid and sped up with the picture; used only where it lifts
        O=P['orch'];x=read(root/O['path']);n=min(len(x),N);orch[:n]=x[:n]
        if O.get('lp'):orch=low(orch,O['lp'],2)
        if O.get('bass'):orch=orch+low(orch,O['bass'][0],2)*(amp(O['bass'][1])-1)       # more weight under the stabs
        if O.get('eq'):orch=peak(orch,*O['eq'])
        if O.get('width'):m=orch.mean(1,keepdims=True);orch=m+(orch-m)*O['width']       # not wider than the band in front of it
        orch=orch*env(O['env'])
    for t_end,a,b,semi,db,pan in P.get('sweeps',[]):        # a guzheng run that ends on t_end (take gliss2), then rings
        if 'gliss2' not in cache:cache['gliss2']=read(gen/'gliss2.mp3')
        x=tune(cache['gliss2'][round(a*rate):round((b+1.2)*rate)].copy(),semi);lay(zheng,t_end-(b-a)/2**(semi/12),x,db,pan,fade=.03);ev.append(('sweep',round(t_end,3),db))
    if P.get('sweeps'):zheng=low(zheng,P.get('sweep_lp',7000),2)
    seqb=np.zeros_like(bells);kits={};count={}
    for b,k,db,pan,ln in P.get('seq',[]):                  # strokes placed one by one on our beats (beat, kit, dB, pan, length)
        if k not in kits:kits[k]=kit(k,cache)
        j=count.get(k,0);count[k]=j+1;x=kits[k][j%len(kits[k])]
        if ln:x=x[:round(ln*rate)]
        put(seqb,beat(b),x,db,pan,tail=min(.03,len(x)/rate*.25));ev.append(('seq',k,b,round(float(db),1)))
    if P.get('picks'):     # guqin plucks as in the first score (same five notes of china-v2/guqin.wav: A3 A3 D4 D3 and a harmonic), (beat, note, semitones, dB, pan)
        pk=[take(QIN,a,b,d) for a,b,d in [(.015,.115,.60),(.665,.795,.80),(3.66,3.81,.97),(13.65,13.82,1.22),(23.66,23.80,1.60)]]
        for b,v,semi,db,pan in P['picks']:put(seqb,beat(b),tune(pk[v],semi),db,pan);ev.append(('pick',b,v,semi,db))
    if P.get('lead'):      # the take's own clapper-drum roll into a gong stroke, laid so that the stroke would fall on the title
        L=P['lead'];x=np.zeros_like(perc);lay(x,title-(L['hit']-L['a']),seg(LG,L['a'],L['b']));seqb+=x*env(L['env'])
    extra=np.zeros_like(bells)
    for t,stem,src,ln,semi,db,pan,*fin in P.get('extra',[]):    # single notes cut from any v11 take (voice, erhu ...); optional fade-in
        if stem not in cache:cache[stem]=read(gen/f'{stem}.mp3')
        x=tune(take(cache[stem],src-.03,src+.08,(ln+.6)*2**(semi/12)),semi)
        if P.get('extra_chop') and t>1:      # vocal-chop style: start just before the note's loudest point, 10 ms fade-in
            n=480;r=np.sqrt((x[:round(.6*rate)//n*n].reshape(-1,n,2)**2).mean((1,2)));i0=max(0,int(np.argmax(r))*n-round(.02*rate))
            x=x[i0:].copy();f=round(.01*rate);x[:f]*=np.linspace(0,1,f)[:,None]
        x=x[:round(ln*rate)]
        if fin:f=round(fin[0]*rate);x=x.copy();x[:f]*=np.linspace(0,1,f)[:,None]
        if len(fin)>1:x=peak(x,*fin[1])      # one piece's own EQ band
        put(extra,t,x,db,pan,tail=min(.4,ln*.4));ev.append(('extra',stem,round(t,3),semi,db))
    if P.get('extra_hp'):extra=high(extra,P['extra_hp'],4)   # kunqu1 has a slow drum under the voice; the voice is all above D#4
    if P.get('extra_eq'):extra=peak(extra,*P['extra_eq'])
    fid=np.zeros_like(bells)
    for t,stem,src,ln,semi,db,pan,fin in P.get('fiddle',[]):    # whole phrases of the opera fiddle, cut by time so its slides stay intact (t, take, from, length, semitones, dB, pan, fade-in)
        if stem not in cache:cache[stem]=read(gen/f'{stem}.mp3')
        x=norm(tune(cache[stem][round(src*rate):round((src+(ln+.05)*2**(semi/12))*rate)].copy(),semi)[:round(ln*rate)]);f=round(fin*rate);x[:f]*=np.linspace(0,1,f)[:,None]
        put(fid,t,x,db,pan,tail=min(.4,ln*.3));ev.append(('fiddle',stem,round(t,3),semi,db))
    if P.get('fiddle'):
        if P.get('fiddle_hp'):fid=high(fid,P['fiddle_hp'],4)
        if P.get('fiddle_lp'):fid=low(fid,P['fiddle_lp'],2)
        if P.get('fiddle_eq'):fid=peak(fid,*P['fiddle_eq'])
    heart=np.zeros_like(bells)
    if P.get('heart'):     # a low pulse that speeds up with the picture: tanggu (low-passed) over a 70->45 Hz thump
        tt=np.arange(round(.6*rate))/rate;f=P.get('heart_hz',41.2)+30*np.exp(-tt/.03)   # settles on E1 so the pulse stays in key
        k=np.sin(2*np.pi*np.cumsum(f)/rate)*np.exp(-tt/.16);k[:48]*=np.linspace(0,1,48)
        thump=norm(np.stack([k,k],1)+.6*deep[:len(k)])[:round(P.get('heart_len',.6)*rate)]   # short thumps leave the breath before the title clear
        for b0,b1,step,d0,d1,dub in P['heart']:
            for b in np.arange(b0,b1-1e-9,step):
                db=d0+(d1-d0)*(b-b0)/max(1e-9,b1-b0);put(heart,beat(b),thump,db,0,tail=min(.12,P.get('heart_len',.6)*.3))
                if dub:put(heart,beat(b)+.17,thump,db-7,0,tail=min(.12,P.get('heart_len',.6)*.3))
            ev.append(('heart',b0,b1,step))
    R=P['rev']
    buses=dict(bells=bells,perc=perc,drum=drum,pipa=pipa,sheng=sheng,drone=drone,extra=extra,heart=heart,seq=seqb,orch=orch,zheng=zheng)
    if P.get('fiddle'):buses['fiddle']=fid
    if P.get('pump'):      # the sustained layers duck under each drum stroke of the last bars and come back, so every cut's hit stays clear
        Q=P['pump'];gp=np.ones(N)
        for b in np.arange(Q['from'],Q['to']+1e-9,.5):
            i=round(beat(b)*rate);n=min(N-i,round(.4*rate));gp[i:i+n]*=1-(1-amp(-Q['depth']))*np.exp(-np.arange(n)/rate/Q.get('tau',.06))
        gp=np.minimum(gp,np.concatenate([gp[240:],np.ones(240)]))[:,None]       # the dip starts 5 ms early, no click
        buses={k_:(v*gp if k_ in Q['on'] else v) for k_,v in buses.items()}
    if P.get('breath'):    # everything but the voice leans back for a moment (the first score did this before its big downbeats)
        gb=env(P['breath']);buses={k_:(v if k_=='extra' else v*gb) for k_,v in buses.items()}
    for f0,g_,q_,t0,t1,on in P.get('carve',[]):    # a band taken out of some layers while another sings in it (f0, dB, Q, from, to, buses)
        w=np.clip(np.minimum((T-t0)/.05,(t1-T)/.05),0,1)[:,None]
        buses={k_:(v*(1-w)+peak(v,f0,g_,q_)*w if k_ in on else v) for k_,v in buses.items()}
    if P.get('stop'):      # as V6 did: whatever is playing lets go within `fade` s at the title, masked by the last stroke
        g=np.clip((title-T)/P['stop']['fade'],0,1);g=(g*g*(3-2*g))[:,None];buses={k_:v*g for k_,v in buses.items()}
    rooms=(stereo_room(buses['bells'],*R['bells'],21)+stereo_room(buses['perc']+buses['drum']+buses['seq'],*R['perc'],22)+stereo_room(buses['pipa'],*R['pipa'],23)
           +stereo_room(buses['sheng'],*R['sheng'],24)+stereo_room(buses['extra'],*R.get('extra',(1.2,.25)),25))
    if P.get('orch') or P.get('sweeps'):rooms=rooms+stereo_room(buses['orch']+buses['zheng'],*R.get('orch',(.66,.30)),28)
    if P.get('fiddle'):rooms=rooms+stereo_room(buses['fiddle'],*R.get('fiddle',R.get('extra',(1.2,.25))),30)   # the fiddle stands in the singer's room
    if P.get('glue'):rooms=rooms+stereo_room(high(buses['perc']+buses['drum']+buses['seq'],180)*env(P['glue']),*R.get('orch',(.66,.30)),29)   # the band's attack (not its lows) in the orchestra's hall
    if P.get('stop') and P['stop'].get('room'):rooms=rooms*np.exp(-np.maximum(T-title,0)/P['stop']['room'])[:,None]   # the hall lets go faster than it would on its own
    if P.get('choke') is not None:      # everything, reverb included, stops this long after the title stroke
        c=title+P['choke'];fl=amp(P.get('choke_floor_db',-200))
        g=(fl+(1-fl)*np.clip(1-(T-c)/.06,0,1))[:,None]   # a floor like the references' near-silence, not digital black
        buses={k_:v*g for k_,v in buses.items()};rooms=rooms*g
    if P.get('hit'):       # the one stroke on the title: drum and guqin left to ring, the gong with a hand on it (highs gone first)
        H=P['hit'];hit=np.zeros_like(bells);x=take(LG,H['src']-.05,H['src']+.06,H['len']);tt=np.arange(len(x))/rate
        lo=low(x,H.get('x1',300),4);hi=high(x,H.get('x2',1500),4);damp=lambda tau:np.where(tt<.04,1,np.exp(-(tt-.04)/tau))[:,None]
        put(hit,title,x if H.get('natural') else lo*damp(H['lo'])+(x-lo-hi)*damp(H['mid'])+hi*damp(H['hi']),H['db'],0,tail=.5)
        put(hit,title,deep,H['deep'],0,tail=.8);put(hit,title,large,H['large'],0,tail=.5);put(hit,title,lq[:round(H.get('qin_len',4.8)*rate)],H['qin'],0,tail=1.0)
        for semi,db,pan,ln in H.get('bells',[]):put(hit,title,tune(bell,semi)[:round(ln*rate)],db,pan,tail=min(.8,ln*.5))
        if H.get('harm') is not None:put(hit,beat(38.63),tune(take(QIN,23.66,23.80,1.6),2),H['harm'],-.08,tail=.5)   # the first score's guqin harmonic, struck just before the title and left hanging over it
        if H.get('eq'):hit=peak(hit,*H['eq'])
        hr=stereo_room(hit,*H.get('room',(.5,.12)),27)
        buses['hit']=hit;rooms=rooms+(high(hr,60) if H.get('natural') else high(low(hr,1200),120));ev.append(('hit',title,H['db']))   # K21: a dark hall, no sub and no highs in the tail
    if P.get('after'):                  # what comes back after the stop
        aft=np.zeros_like(bells)
        for t,kind,semi,db,pan in P['after']:
            if kind=='bell':put(aft,t,tune(bell,semi)[:round(3.2*rate)],db,pan,tail=.8)
            elif kind=='qin':put(aft,t,lq,db,pan,tail=1.0)
            elif kind=='drop':
                kk=np.clip((T-t)/1.0,0,1);ff=33+25*np.exp(-4*kk)
                aft+=(amp(db)*np.where(T>=t,np.sin(2*np.pi*np.cumsum(ff)/rate)*np.exp(-np.maximum(T-t,0)/2.2)*np.minimum(1,(T-t)/.012),0))[:,None]*np.ones((1,2))
            ev.append(('after',kind,round(t,3),db))
        buses['after']=aft
        if not P.get('after_dry'):rooms=rooms+stereo_room(aft,1.4,.25,26)
    finish(name,buses,rooms,ev,limit=P.get('limit',.78),clip=P.get('clip'))

if __name__=='__main__':
    n=sys.argv[1] if len(sys.argv)>1 else 'O1'
    build_k(n) if n in KPLANS else build(n)
