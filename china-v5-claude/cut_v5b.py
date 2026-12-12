"""V5b cut: replaces V4 frames 328–477 (13.667–19.875 s), 24 fps, start inclusive.
kind   which motion module draws the shot (v5b.py); 'still' means no motion: inert materials stay put, as in Opus
plate  plates/<name>.png framed by lock.py so the crest sits on the shared line (50.5 % of frame height)
sag    target screen sag at the frame edges (fraction of height); the framing zooms in to flatten an arc, never out
smax   zoom cap, to keep enlarged plates sharp
xv     horizontal position of the crest on screen (default 0.5)
top    what the upper half holds; link: what carries the eye in from the previous shot"""
START,END=328,477
SHOTS=[
 dict(start=328,kind='blender',src='blender/qinghua_frames',top='深蓝夜色，笔从顶边落下',link='V4 青铜环的弧 → 盘口；切在重击上，亮天空换成暗场'),
 dict(start=353,kind='ink',plate='ink',sag=.18,smax=1.45,top='宣纸留白，一方印',link='笔尖的位置 = 墨笔落笔处，墨线接着向右写出去'),
 dict(start=365,kind='bridge',plate='cablebridge',sag=.06,smax=1.2,top='斜拉索的细线',link='飞白的枯笔丝 → 钢索；桥面上车灯继续向右走'),
 dict(start=378,kind='drum',plate='drum',sag=.10,smax=1.25,top='双手和鼓槌，击下扬起灰',link='桥灯一排 → 铜钉一排；重击 + 提速'),
 dict(start=390,kind='umbrella',plate='umbrella',sag=.16,smax=1.42,top='一整块青绿',link='鼓身的红 → 伞面的红；伞在转'),
 dict(start=401,kind='still',plate='go',sag=.15,smax=1.32,dof=5.0,top='虚焦的棋盘格线',link='伞骨的放射线 → 棋盘线；红弧 → 黑弧'),
 dict(start=413,kind='tiehua',plate='tiehua',sag=.15,smax=1.32,top='铁花炸开、落下',link='黑棋子 → 黑山头，同一条黑弧'),
 dict(start=424,kind='still',plate='robe2',sag=.16,smax=1.42,top='明黄缎面，空',link='金色火星 → 金线；黑 → 亮黄，重击 + 提速'),
 dict(start=430,kind='embers',plate='dragon2',sag=.22,smax=1.25,xv=.42,top='夜色、余烬，龙头在右缘昂起',link='龙袍 → 舞龙；亮 → 暗'),
 dict(start=435,kind='still',plate='dunhuang2',dc=-.039,sag=.22,smax=1.45,top='赭色泥壁，一截飘带',link='龙鳞的金红 → 背光的彩条'),
 dict(start=440,kind='still',plate='bamboo',sag=.16,smax=1.38,dof=3.0,top='竹竿竖线',link='石绿 → 青苔与竹'),
 dict(start=445,kind='still',plate='panda2',sag=.26,smax=1.45,top='嫩绿，两只耳朵',link='同一片竹林，弧线换成熊猫头顶'),
 dict(start=451,kind='steam',plate='xiaolongbao',shade=.35,sag=.17,smax=1.4,top='热气',link='白毛 → 白面皮'),
 dict(start=456,kind='still',plate='celadon2',sag=.14,smax=1.2,top='粉灰纸背景，空',link='面皮的软白 → 釉面的青'),
 dict(start=461,kind='still',plate='opera',shade=.5,ink='light',sag=.27,smax=1.5,top='绒球、珍珠立满',link='青釉 → 点翠的青；空 → 满'),
 dict(start=466,kind='orbit',plate='tiangong_centred',sag=.09,smax=1.2,top='黑，空间站缓缓移过',link='满 → 空；凤冠的弧 → 地球的弧'),
 dict(start=472,kind='still',plate='greatwall3',sag=.17,smax=1.3,top='晨空，敌楼在左',link='地平线 → 山脊；接片名镜的田埂'),
]
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
