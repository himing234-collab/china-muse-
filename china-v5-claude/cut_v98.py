"""V9.8 (2026-11-30): V9.7 after the review in 差距分析.md ("V9.7 审片"). cut_v9.py stays as V9.7; every other shot is V9.7's.
  2.29 s  the paper-cut window is a real clip: branch shadows sway behind the paper and the low sun shows through the cut scales
  6.46 s  千里江山图 from the 153,767 px Commons scan, the round hill filling more of the frame (gen/qianli_wash2.py)
 11.08 s  Go: the fingers leave the white stone they have just set down
 11.62 s  FAST: mist drifts between the peaks under the same slow push
 18.33 s  the bamboo grove and bridge become the sawn end of one culm, the grove out of focus behind it
 19.42 s  the Earth's limb from Tiangong cuts straight to the terrace dyke (the 0.21 s line drawing is gone):
          cloud lies under both arcs, one seen from orbit, one mirrored in a paddy"""
import copy,cut_v9
SHOTS=copy.deepcopy(cut_v9.SHOTS)
def at(f):return next(i for i,s in enumerate(SHOTS) if s['start']==f)
# V9.7 lit a still with a computed dawn (kind 'window'); the clip was generated from that same framed still (gen/first98.py)
SHOTS[at(55)]=dict(start=55,kind='video',clip='v98_window',inp=30,plate='plates6/s02_chuanghua',top='白窗纸、枝影、日光',
    link='月亮 → 窗纸后的太阳；枝影在窗纸上摇，日光从鱼鳞的镂空里透出来')
# the clip stacks the new stone on the old one as it lands (frames 40-50), so the shot starts after it: fingers resting on the stone, then gone
SHOTS[at(266)]=dict(start=266,kind='video',clip='v98_go',inp=75,plate='plates9/go3_d',top='棋盘、落子的手',
    link='铜锣的暗 → 黑云子撑满全幅；剪点上子已落定，手指抬起离开')
SHOTS[at(279)]=dict(start=279,kind='video',clip='v98_fast',inp=36,vpush=.07,plate='plates6/s14_fast',sag=.13,smax=1.2,ink='light',shade=.3,top='晨雾和远山',
    link='棋子的弧 → 天眼的锅沿；雾在峰林间流，推镜保留')
SHOTS[at(440)]=dict(start=440,kind='still',plate='plates9/bam_a',sag=.2,smax=1.25,top='虚化的竹林',vib=.8,
    link='敦煌的色带 → 毛竹的断面：青皮、维管束的点、空心；竹林虚在后面')
# V9.7 washed in a 1.86x enlargement of the 1,600 px scan (soft, the hill a quarter of the frame wide). Same wash, 153,767 px scan, closer
SHOTS[at(155)]=dict(start=155,kind='frames',src='gen/qianli_wash2',first=0,dy=0,plate='plates9/qianli_dome',sag=.09,smax=1.8,vib=.25,top='旧绢的天',
    link='靛蓝的弧 → 绢上一座青山；剪点上石青已经在，绿坡、沙岸、远山随后洇出来')
del SHOTS[at(472)]                                  # Tiangong now holds 466-477 and cuts to the terrace
TITLES=cut_v9.TITLES;START,END=cut_v9.START,cut_v9.END
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
