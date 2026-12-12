"""V9.14 (2026-12-01): V9.13's signature as a handle for TikTok / X ('@zahT3'), letters set a little wider so the small line holds on the water."""
import copy,cut_v913
SHOTS=copy.deepcopy(cut_v913.SHOTS)
TITLES=cut_v913.TITLES;START,END=cut_v913.START,cut_v913.END
CREDIT=dict(cut_v913.CREDIT,text='@zahT3',track=.07,size=40,y=.895)   # 40 px: about 8 pt when the film plays letterboxed on a phone held upright
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
