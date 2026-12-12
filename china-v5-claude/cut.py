"""V5 trial cut: replaces V4 frames 328–477 (13.667–19.875 s). 24 fps, start inclusive.
Edit this table, then run render.py. Coordinates are fractions of the source plate / of the 1920×1080 frame.

start  first timeline frame of the shot (same numbering as V4)
plate  plates/<name>.png, or 'dish' for the Blender frames in blender/dish_frames
pivot  (x, y) point on the plate that is pinned to `at`; y is the arc crest unless noted
at     (x, y) where the pivot sits on screen
zoom   (start, end) multiplier on top of the smallest scale that still covers the frame
drift  (x, y) px the picture travels over the shot
punch  extra scale on the first frames, for shots that land on a drum hit
title_at / title_shade  optional: title anchor height, and how strongly the plate is shaded under the word
upper  what occupies the upper half; link  what carries the eye in from the previous shot
"""
START,END=328,477
SHOTS=[
 dict(start=328,plate='qinghua_hand',pivot=(.275,.445),at=(.3125,.515),zoom=(1.00,1.035),drift=(0,0),punch=0,
      upper='手和笔从顶边进来',link='V4 青铜环的刻度弧 → 罐肩；笔尖落在弧上'),
 dict(start=341,plate='dish',pivot=(.5,.5),at=(.5,.5),title_at=.485,zoom=(1,1),drift=(0,0),punch=0,
      upper='笔杆斜穿上半幅',link='笔尖留在同一屏幕位置；罐肩那道湿线变成盘口的弦纹，盘在轮上真转'),
 dict(start=353,plate='ink',pivot=(.46,.395),at=(.5,.485),zoom=(1.0,1.0),drift=(-26,0),punch=0,
      upper='留白，只有一方朱印',link='钴蓝弦纹 → 一笔浓墨，同一条弧，向右出飞白'),
 dict(start=365,plate='cablebridge',pivot=(.5,.565),at=(.5,.53),zoom=(1.0,1.03),drift=(0,0),punch=0,
      upper='斜拉索穿出顶边',link='飞白的枯笔丝 → 钢索；墨弧 → 桥面'),
 dict(start=378,plate='drum',pivot=(.5,.435),at=(.5,.505),zoom=(1.0,1.0),drift=(0,0),punch=.05,
      upper='两只手和鼓槌压下来',link='桥面一排灯 → 鼓沿一排铜钉；切点落在重击上'),
 dict(start=390,plate='lantern',pivot=(.5,.455),at=(.5,.505),zoom=(1.0,1.03),drift=(0,0),punch=0,
      upper='满天灯笼',link='鼓身的红 → 灯笼的红；铜钉 → 金骨'),
 dict(start=401,plate='umbrella',pivot=(.5,.455),at=(.5,.505),zoom=(1.0,1.0),drift=(14,0),punch=0,
      upper='一整块青绿，空',link='灯笼骨 → 伞骨，红不变，背景骤然清空'),
 dict(start=407,plate='go',pivot=(.5,.42),at=(.5,.505),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='棋盘格线和远处棋子',link='伞骨的放射线 → 棋盘的透视线；红弧 → 黑弧'),
 dict(start=413,plate='tiehua',pivot=(.5,.565),at=(.5,.53),zoom=(1.0,1.07),drift=(0,0),punch=0,
      upper='铁花炸满',link='黑棋子 → 黑山头；这一镜留足一拍'),
 dict(start=424,plate='dragon',title_shade=.45,pivot=(.47,.42),at=(.5,.505),zoom=(1.0,1.0),drift=(-18,0),punch=.05,
      upper='龙头昂在弧线上方',link='铁花的金 → 龙鳞的金；切点落在重击上'),
 dict(start=430,plate='caisson',title_shade=.5,pivot=(.5,.47),at=(.5,.52),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='斗拱彩画铺满',link='布龙 → 藻井里的金龙'),
 dict(start=435,plate='robe',pivot=(.5,.50),at=(.5,.52),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='龙爪和五色云',link='木雕金龙 → 刺绣龙爪；金圈 → 海水江崖的浪弧'),
 dict(start=440,plate='dunhuang',title_shade=.5,pivot=(.5,.44),at=(.5,.505),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='飞天飘带横过',link='绣线的彩条弧 → 壁画的彩条弧'),
 dict(start=445,plate='bamboo',pivot=(.5,.50),at=(.5,.52),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='竹竿竖线排满',link='石绿颜料 → 青苔和竹'),
 dict(start=451,plate='panda',pivot=(.5,.40),at=(.5,.50),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='两只耳朵探出弧线',link='同一片竹林，弧线换成熊猫头顶'),
 dict(start=456,plate='xiaolongbao',pivot=(.5,.50),at=(.5,.52),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='蒸汽',link='白毛 → 白面皮，褶子收到顶'),
 dict(start=461,plate='opera',title_shade=.55,pivot=(.5,.5),at=(.5,.52),zoom=(1.0,1.0),drift=(0,0),punch=0,
      upper='绒球和珠子立满',link='蒸汽散开 → 绒球散开'),
 dict(start=466,plate='tiangong_centred',pivot=(.5,.5),at=(.5,.53),zoom=(1.0,1.0),drift=(0,0),punch=.05,
      upper='空间站悬在黑里',link='最暗的一镜；地球边缘就是那条弧'),
 dict(start=472,plate='greatwall',pivot=(.435,.552),at=(.424,.549),title_at=.305,zoom=(1.0,1.0),drift=(0,0),punch=.04,
      upper='晨空，敌楼立在脊上',link='轨道 → 山脊；敌楼的位置正是 V4 片名镜里行人起步的位置'),
]
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
