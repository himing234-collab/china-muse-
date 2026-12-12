"""V9.10 (2026-12-01): V9.9 plus two shots where the written character is the object, and FAST rebuilt as it really stands.
  6.46 s  千里江山图 holds one beat (the wash has landed by frame 11) and hands the second beat to
  6.96 s  a revolving type table: rows of carved wooden type follow the rim
  7.46 s  黄山 holds one beat and hands the second to
  7.96 s  a luopan: rings of characters around the needle well; the compass that reads mountains sits between the mountain and the jade disc
 11.62 s  FAST with its six towers and the feed cabin hung from six cables (the V9.8 clip had two cables, no towers, the cabin lying in the dish)"""
import copy,cut_v99
SHOTS=copy.deepcopy(cut_v99.SHOTS)
def at(f):return next(i for i,s in enumerate(SHOTS) if s['start']==f)
SHOTS.insert(at(179),dict(start=167,kind='still',plate='plates9/type_c',sag=.15,smax=1.3,top='虚化的晾纸',
    link='绢上的青山 → 转轮字盘的盘沿；一排排木活字顺着弧排开'))
SHOTS.insert(at(204),dict(start=191,kind='still',plate='plates9/luo_b',sag=.2,smax=1.3,top='灰白墙面',
    link='黄山的林冠 → 罗盘的盘沿；一圈圈字绕着天池'))
# Seedance dropped every fifth frame in this clip (analysis/cadence.py: judder, phase 2), so it is rebuilt at even steps (gen/retime.py v910_fast 40 24 2)
SHOTS[at(279)].update(kind='frames',src='gen/retimed/v910_fast',first=0,dy=0)
TITLES=cut_v99.TITLES;START,END=cut_v99.START,cut_v99.END
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
