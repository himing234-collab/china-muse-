"""V9.11 (2026-12-01): V9.10 with its two added stills turned into moving shots.
  6.96 s  a closer type table (three rows, the characters large enough to read as characters), turning slowly: the type glides along the rim
  7.96 s  the luopan's plate turns under a needle that holds its direction; rim and crest stay where the still had them"""
import copy,cut_v910
SHOTS=copy.deepcopy(cut_v910.SHOTS)
def at(f):return next(i for i,s in enumerate(SHOTS) if s['start']==f)
# Seedance dropped every fifth frame of the type-table clip (analysis/cadence.py: judder, phase 2): rebuilt with gen/retime.py v911_type 0 12 2
SHOTS[at(167)]=dict(start=167,kind='frames',src='gen/retimed/v911_type',first=0,dy=0,plate='plates9/type_d',sag=.15,smax=1.3,top='暖白墙面',
    link='绢上的青山 → 转轮字盘的盘沿；木活字顺着弧慢慢转过去')
SHOTS[at(191)]=dict(start=191,kind='video',clip='v911_luo',inp=2,plate='plates9/luo_b',sag=.2,smax=1.3,top='灰白墙面',
    link='黄山的林冠 → 罗盘的盘沿；盘面转，磁针不动')
TITLES=cut_v910.TITLES;START,END=cut_v910.START,cut_v910.END
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
