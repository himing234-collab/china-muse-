"""Check generated clips for the 30->24 fps drop judder: per frame pair, median flow magnitude on textured pixels;
a clip that drops every 5th frame of a 30 fps render shows one phase (n % 4) with ~2x the step of the other three.
python3 cadence.py clip.mp4 [...]"""
import sys,numpy as np,cv2 as cv
DIS=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
def steps(path):
    cap=cv.VideoCapture(path);g=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        g.append(cv.cvtColor(cv.resize(f,(480,270),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY))
    out=[]
    for k in range(1,len(g)):
        fl=DIS.calc(g[k-1],g[k],None);tex=np.hypot(cv.Sobel(g[k-1],cv.CV_32F,1,0),cv.Sobel(g[k-1],cv.CV_32F,0,1))
        m=np.hypot(fl[...,0],fl[...,1])[tex>np.percentile(tex,70)]
        mm=np.hypot(fl[...,0],fl[...,1]);out.append(float(np.mean(mm[mm>np.percentile(mm,90)])))
    return np.array(out)
for p in sys.argv[1:]:
    s=steps(p);n=np.arange(1,len(s)+1)
    # ratio of each pair to the mean of its 4 neighbours (2 before, 2 after), grouped by phase of the pair index
    r=np.array([s[i]/max(1e-3,np.mean(np.r_[s[max(0,i-2):i],s[i+1:i+3]])) for i in range(len(s))])
    ph=[float(np.median(r[(n%4)==q])) for q in range(4)]
    # the phase here labels the doubled step n -> n+1 as (n+1) % 4; retime.py wants n % 4, one less (V9.10/V9.11 were rebuilt with the label)
    q=int(np.argmax(ph))
    print(f"{p.split('/')[-1]:22} median step {np.median(s):5.2f}px  phase ratios {' '.join(f'{x:.2f}' for x in ph)}  -> {f'JUDDER phase {q}  (retime.py phase {(q-1)%4})' if max(ph)>1.35 else 'even'}")
