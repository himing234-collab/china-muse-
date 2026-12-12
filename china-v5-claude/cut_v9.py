"""V9: V8.3 after the viewers' review of 2026-11-28 (see 差距分析.md, 观众意见审核). Every other shot is V8.3's.
  6.46 s  the real 千里江山图 (Wang Ximeng, 1113; public-domain scan, Wikimedia Commons), a stretch where the range's skyline sits on the line
  7.46 s  Huangshan: a range of granite peaks out of the cloud sea (Seedream + Seedance 2.0 mini), no lone pine on a dome
  8.50 s  a larger jade bi whose rim crosses the frame gently, with V4's light sweep (gen/jade9.py)
 16.25 s  the oil-paper umbrella modelled in Blender (blender/umbrella.py); V9.1: a photograph made from that model's frame (plates9/umb_b), held still
 V9.5: every shot richer (`vib`, see v9.py), except the monochrome rests
 19.67/19.88 s  real-looking Yuanyang terraces; the farmer walks on the right half, continuing the opening walker's direction
                (Seedance 2.0 1080p, 30->24 fps drops rebuilt by gen/fillgaps.py)"""
import copy,cut_v8
SHOTS=copy.deepcopy(cut_v8.SHOTS)
def at(f):return next(i for i,s in enumerate(SHOTS) if s['start']==f)
# V9 used plates9/qianli_real (a stretch of peaks: real, but its skyline was jagged and broke the match cut)
SHOTS[at(155)].update(kind='frames',src='gen/qianli_wash',first=0,dy=0,plate='plates9/qianli_dome',dc=-.044,sag=.09,smax=1.8,xv=.43,top='旧绢的天',link='靛蓝的弧 → 原画卷首一座浑圆的青山，山顶就是那道弧；V9.6 去掉卷轴展开（剪点那一刻山还卷在轴里，弧接不上）；V9.7 不再推镜，改成在绢上渲染（gen/qianli_wash.py）：剪点时山顶的石青已经湿在绢上，颜色再往外洇开')
# V9: v9_huangshan (a cluster of peaks; real, but its jagged skyline broke the match cut). V9.2: one forested granite summit whose crest is the arc
SHOTS[at(179)]=dict(start=179,kind='video',clip='v9b_huangshan',plate='plates9/hs3_i',inp=40,top='天空，林冠的弧',link='画里的圆山 → 真的圆山；林冠就是那道弧，云在山脚流')
SHOTS[at(204)].update(src='gen/jade9',first=0,dy=0,plate='plates9/jade_a',sag=.15,smax=1.35,link='黄山的白 → 玉璧；光沿玉缘由左移到右')
# V9 used the Blender render itself (blender/umbrella_frames, kind 'blender'); V9.1 uses a photograph made from it (Seedream, Blender frame as the structure reference)
# V9.1 held this photograph still; V9.2 turns it: Seedance 2.0 mini from the framed photo, steps evened out by gen/evenspeed.py
SHOTS[at(390)]=dict(start=390,kind='frames',src='gen/retimed/v9_umbrella_turn',first=0,dy=0,plate='plates9/umb_b',sag=.22,smax=1.3,top='青绿墙面',link='鼓身的红 → 伞面的红；结构按 Blender 模型：骨尖系线，伞沿是骨尖之间的直线段，伞骨汇向画外的伞心')
SHOTS[at(472)].update(src='video:v9c_terrace@8',plate='plates9/tr4_d',dy=0)   # V9 traced v9_terrace (dy 50); the V9.2 clip is already framed   # dy as the title shot, so the drawn lines become the real dykes in place
# V9: retimed v9_terrace (diagonal terrace lines; real, but no arc). V9.2: a hill wrapped in terraces, the top terrace's rim is the arc
# V9.2: v9b_terrace (a hill wrapped in terraces: the arc was there, but it read as a layered cake). V9.3: a broad flooded terrace mirrors the dawn sky, its far dyke is the arc
SHOTS[at(477)]=dict(start=477,kind='video',clip='v9c_terrace',inp=8,plate='plates9/tr4_d',top='晨雾；"China"',link='图线变成真的田埂；片名；水面上下都是天光，农人在右半边沿田埂往右走，接开场长城上提灯人的方向')
SHOTS[at(266)]=dict(start=266,kind='still',plate='plates9/go_b',sag=.15,smax=1.55,top='虚焦的棋盘和窗光',link='铜锣的暗 → 黑云子；棋子的弧接天眼的锅沿。V9.4 换成真照片：长焦贴棋盘，背景是镜头本身的虚化，去掉代码加的 dof')
# V9.5 (after the user's review of 2026-11-30): micro shots in the references' manner, still recognisably Chinese and on the arc
# V9.5 used v95_indigo (fibres stood up from the cloth like fur: not how dye behaves). V9.6: a stain spreading flat in the weave
SHOTS[at(130)]=dict(start=130,kind='video',clip='v96_indigo',inp=4,plate='plates9/ind2_d_framed',top='白棉布',link='窑火的暗 → 白布；一滴靛蓝在湿棉布里沿经纬线平着化开，染迹的远边就是那道弧')
SHOTS[at(204)]=dict(start=204,kind='still',plate='plates9/jade4_b_framed',sag=.25,smax=1.0,top='暗底',link='黄山的白 → 暗底里自己发光的玉缘；深绿，接画马')
SHOTS[at(266)]=dict(start=266,kind='still',plate='plates9/go3_d',sag=.15,smax=1.3,top='棋盘、一白两黑',link='铜锣的暗 → 黑云子撑满全幅；后面的棋盘和棋子虚着但认得出')
# V9 pulled the flash shots' chroma down (wrong direction: the references are richer than us). V9.5: richer everywhere, monochrome rests kept
for f in (424,430,435,440,445,451,456,461):SHOTS[at(f)]['vib']=.8
for f in (80,241,316,353,472):SHOTS[at(f)]['vib']=0      # the clay, rubbing, drawings and ink stay the film's monochrome rests
SHOTS[at(477)]['vib']=.35
TITLES=cut_v8.TITLES;START,END=cut_v8.START,cut_v8.END
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
