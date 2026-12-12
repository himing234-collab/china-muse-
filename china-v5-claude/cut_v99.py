"""V9.9 (2026-12-01): V9.8 with the indigo shot regenerated so the dye visibly spreads (5.42 s). cut_v98.py stays as V9.8.
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v98.py --cut cut_v99 --name v99 ; ./export8.sh v99 v98"""
import copy,cut_v98
SHOTS=copy.deepcopy(cut_v98.SHOTS)
def at(f):return next(i for i,s in enumerate(SHOTS) if s['start']==f)
# V9.6-V9.8 used v96_indigo frames 4-28, where the stain hardly moves (later its fringe curls up off the cloth)
SHOTS[at(130)]=dict(start=130,kind='frames',src='gen/retimed/v99_indigo',first=0,dy=0,plate='plates9/ind2_d_framed',top='白棉布',
    link='窑火的暗 → 白布；靛蓝在湿棉布里往外洇，染迹的前沿在镜头中段越过那条线（gen/indigo99.py）')
TITLES=cut_v98.TITLES;START,END=cut_v98.START,cut_v98.END
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
