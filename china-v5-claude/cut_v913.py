"""V9.13 (2026-12-01): V9.12 signed. 'zahT3' in the title's own face, small, in the water under 'China'; it comes up a second and a half
after the title and holds to the end."""
import copy,cut_v912
SHOTS=copy.deepcopy(cut_v912.SHOTS)
TITLES=cut_v912.TITLES;START,END=cut_v912.START,cut_v912.END
CREDIT=dict(text='zahT3',start=514,fade=18,size=30,x=.5,y=.9,opacity=.72,ink=(.10,.09,.13))
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
