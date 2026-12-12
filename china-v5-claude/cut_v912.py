"""V9.12 (2026-12-01): V9.11 with the indigo shot rebuilt so its edge stays one clean arc (gen/indigo912.py).
  5.42 s  the stain still spreads, but half as far (source frames 1-9 instead of 0-18), in-betweened by optical flow and with its acutance restored;
          the front sits 0.7 % under the shared line at the cut in and about 1 % over it at the cut out (V9.9: 1.1 % under, 2.8 % over)"""
import copy,cut_v911
SHOTS=copy.deepcopy(cut_v911.SHOTS)
def at(f):return next(i for i,s in enumerate(SHOTS) if s['start']==f)
SHOTS[at(130)].update(src='gen/retimed/v912_indigo')
TITLES=cut_v911.TITLES;START,END=cut_v911.START,cut_v911.END
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
