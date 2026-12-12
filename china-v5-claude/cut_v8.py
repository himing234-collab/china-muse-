"""V8: the whole film, rebuilt from the shots the user liked, frames 0–576 at 24 fps (start inclusive). Titles and music timing are V4's.
kind    still (move: camera truck/push/swing or light glint/glow/dust; never the object itself) | video (gen/video/<clip>.mp4, `inp` = first clip frame used) | window (light through paper) |
        drawing (line drawing traced from `src`) | blender | ink | bridge | umbrella | tiehua | embers | steam | orbit | title
plate   plate path without .png (plates6/... are Seedream 2560x1440, the rest GPT Image 1664x936); its arc comes from lock.json
sag     wanted screen sag at the frame edges (fraction of height); smax caps the zoom; xv = crest x on screen
top     what fills the upper half; link: what the eye carries in from the previous shot"""
SHOTS=[
 dict(start=0,  kind='video',clip='v01_wall_moon',plate='plates6/s01_wall_moon',sag=.16,smax=1.15,inp=8,top='满月、深蓝夜空；城上一点红灯笼',link='开场：一条山脊'),
 dict(start=55, kind='window',plate='plates6/s02_chuanghua',sag=.22,smax=1.3,xv=.45,top='白窗纸、窗棂影',link='月光的白 → 窗纸的白；灯笼的红 → 剪纸的红'),
 dict(start=80, kind='video',clip='v03_wheel',plate='plates6/s03b_wheel',sag=.30,smax=1.45,inp=30,vz=dict(s=1.06,ay=1.),top='白墙，两只手压在泥顶',link='鲤鱼背 → 湿泥的顶'),
 dict(start=105,kind='video',clip='v04_kiln',plate='plates6/s04_kiln',sag=.33,smax=1.5,inp=20,vz=dict(s=1.10,ay=0.),top='烟熏的窑壁',link='泥坯 → 窑火；亮转暗'),
 dict(start=130,kind='frames',src='gen/v4batik',first=130,dy=26,top='白，蜡留白的轮纹',link='窑火 → 靛蓝染液漫开（V4 的蓝染显影）'),
 dict(start=155,kind='scroll',plate='plates7/qianli',sag=.18,smax=1.3,top='旧绢的天；卷轴向左滚开',link='茶汤的琥珀 → 旧绢；山随卷轴展开'),
 dict(start=179,kind='video',clip='v07_huangshan',plate='plates6/s07b_huangshan',sag=.26,smax=1.45,inp=40,top='天空，一棵松',link='画里的山 → 真的山'),
 dict(start=204,kind='frames',src='gen/v4jade',first=334,dy=-15,top='暗紫，光从玉里透出',link='黄山的白 → 玉璧透光（V4）'),
 dict(start=216,kind='frames',src='gen/retimed/v_horse',first=0,dy=0,plate='plates7/horse',sag=.12,smax=1.5,top='驿使和奔马',link='玉璧 → 丝路上的驿马；暗转亮，马蹄踩着那条线（取片段第 34–44 帧，按 30 fps 原始节拍补回丢掉的帧，0.8 倍速）'),
 dict(start=229,kind='still',plate='plates6/s12_lacquer',sag=.18,smax=1.4,top='浅灰',link='画马的白墙 → 剔红'),
 dict(start=241,kind='still',plate='plates6/s11_rubbing',sag=.22,smax=1.45,top='白宣纸',link='剔红的雕花 → 拓片的回纹'),
 dict(start=254,kind='strike',plate='plates6/s13_gong',sag=.22,smax=1.45,top='黑',link='白纸 → 黑场铜锣；敲击落在 254 帧的重拍'),
 dict(start=266,kind='still',plate='go',sag=.15,smax=1.32,dof=5.0,top='虚焦的棋盘',link='铜锣的暗 → 黑棋子；棋子的弧接天眼的锅沿（V5b 的围棋）'),
 dict(start=279,kind='still',plate='plates6/s14_fast',sag=.13,smax=1.2,move=dict(zoom=(1.0,1.07)),top='晨雾和远山',link='铜锣 → 天眼；重击，"There’s"'),
 dict(start=303,kind='still',plate='plates6/s15_fan',dc=-.037,sag=.22,smax=1.45,top='明黄墙面',link='天眼的圆 → 团扇的圆'),
 dict(start=316,kind='drawing',src='plates6/s17_armillary',plate='plates6/s17_armillary',sag=.2,smax=1.4,top='蓝图上的刻度线',link='扇骨 → 图纸'),
 dict(start=322,kind='still',plate='plates6/s17_armillary',sag=.2,smax=1.4,top='冬日蓝天',link='同一道环，从图纸到青铜'),
 dict(start=328,kind='blender',src='blender/qinghua_frames',top='深蓝暗场，笔从顶边落下',link='青铜环 → 盘口；亮转暗，重击'),
 dict(start=353,kind='ink',plate='ink',sag=.18,smax=1.45,top='宣纸留白，一方印',link='笔尖的位置 = 墨笔落笔处'),
 dict(start=365,kind='trails',plate='cablebridge',sag=.06,smax=1.2,top='斜拉索',link='飞白 → 钢索'),
 dict(start=376,kind='video',clip='v_drum',plate='plates6/drum3',sag=.10,smax=1.15,xv=.33,inp=24,top='双臂和鼓槌砸下',link='桥面 → 鼓面；提前两帧切入，鼓槌在 378 帧的重击上落下'),
 dict(start=390,kind='frames',src='gen/retimed/v_umbrella',first=0,dy=3,plate='umbrella',sag=.16,smax=1.42,top='一整块青绿',link='鼓身的红 → 伞面的红；伞绕伞柄真转（Seedance 2.0 mini 生成，按 30 fps 原始节拍重排去掉跳帧）'),
 dict(start=401,kind='heat',plate='plates7/thermal',sag=.2,smax=1.35,top='热气冲起',link='红伞 → 热像里的紫砂壶；热 → 下一镜的铁花'),
 dict(start=413,kind='tiehua',plate='tiehua',sag=.15,smax=1.32,top='铁花',link='热气 → 铁水'),
 dict(start=424,kind='still',plate='robe2',sag=.16,smax=1.42,top='明黄缎面',link='金火星 → 金线；重击 + 提速'),
 dict(start=430,kind='embers',plate='dragon2',sag=.22,smax=1.25,xv=.42,top='夜色、余烬、龙头',link='龙袍 → 舞龙'),
 dict(start=435,kind='still',plate='dunhuang2',dc=-.039,sag=.22,smax=1.45,top='赭色泥壁',link='金红 → 彩条'),
 dict(start=440,kind='still',plate='bamboo',sag=.16,smax=1.38,dof=3.0,top='竹竿',link='石绿 → 青苔'),
 dict(start=445,kind='still',plate='panda2',sag=.26,smax=1.45,top='嫩绿、两只耳朵',link='竹林 → 熊猫'),
 dict(start=451,kind='steam',plate='xiaolongbao',shade=.35,sag=.17,smax=1.4,top='热气',link='白毛 → 白面皮'),
 dict(start=456,kind='still',plate='celadon2',sag=.14,smax=1.2,top='粉灰空背景',link='面皮 → 青釉'),
 dict(start=461,kind='still',plate='opera',shade=.5,ink='light',sag=.27,smax=1.5,top='绒球、珍珠',link='青釉 → 点翠'),
 dict(start=466,kind='orbit',plate='tiangong_centred',sag=.09,smax=1.2,top='黑、空间站',link='满 → 空'),
 dict(start=472,kind='drawing',src='video:v_title@6',plate='plates6/terrace2',sag=.18,smax=1.2,top='等高线图纸',link='地球边缘 → 田埂的图线'),
 dict(start=477,kind='video',clip='v_title',plate='plates6/terrace2',sag=.18,smax=1.2,inp=6,top='晨雾；"China"',link='图线变成真的田埂；片名'),
]
TITLES=(('There’s',279,328),('more to',328,376),('discover',376,477),('China',477,576))   # every word changes on a picture cut
START,END=0,576
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
