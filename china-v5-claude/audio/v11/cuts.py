"""Does each picture cut get a stroke? python3 -I cuts.py <wav> [...]
For every cut of the V9.8 picture: the nearest onset in the music and how far it is from the cut (ms; + = after the cut).
A cut counts as covered when an onset falls within one frame (41.7 ms). The last ten cuts before the title are the fast ones."""
import sys
import numpy as np, librosa, subprocess as sp
CUTS=[55,80,105,130,155,179,204,216,229,241,254,266,279,303,316,322,328,353,365,376,390,401,413,424,430,435,440,445,451,456,461,466,477]
SR=22050;H=64
for p in sys.argv[1:]:
    y=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac','1','-f','f32le','-']),'<f4').astype(float)
    e=librosa.onset.onset_strength(y=y,sr=SR,hop_length=H);on=librosa.onset.onset_detect(onset_envelope=e,sr=SR,hop_length=H,units='time',delta=.05,backtrack=False)
    d=[(on[np.argmin(np.abs(on-c/24))]-c/24)*1000 for c in CUTS];ok=[abs(v)<=41.7 for v in d]
    print(f'{p.split("/")[-1]}: {sum(ok)} of {len(CUTS)} cuts covered; fast cuts (last 10 before the title) {sum(ok[-11:-1])} of 10; title {d[-1]:+.0f} ms')
    print('   '+' '.join(f'{c}:{v:+.0f}' if o else f'[{c}:{v:+.0f}]' for c,v,o in zip(CUTS,d,ok)))
