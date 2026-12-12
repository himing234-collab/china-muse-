"""cut_r1: 《China》复刻（Muse 版）的剪辑表。
按 AGENTS.md 规矩 7：原来的剪辑表不改，调参写进这个新文件。照 cut_v915.py 的写法：
SHOTS=copy.deepcopy(cut_v915.SHOTS)，沿用 TITLES、START、END、CREDIT，抄它的 at() 和 schedule()，再改要改的镜头。
新素材（Muse Image / Muse Video）生成后，按新的 lock.json 和 cadence 量出的结果，在这里逐镜改参数。"""
import copy,cut_v915
SHOTS=copy.deepcopy(cut_v915.SHOTS)
TITLES=cut_v915.TITLES;START,END=cut_v915.START,cut_v915.END
CREDIT=cut_v915.CREDIT
def at(k):return next(i for i,s in enumerate(SHOTS) if s['start']==k)
# ================= 本版改动（原剪辑表 cut_v915.py 不动，都写在这里）=================
# 改动 1：素材换成 Muse 底图。plate 一律是 lock.json 里的键（也就是底图文件名）。
# 改动 2：原片的逐帧镜头、代码动画、Blender 镜头改成 Muse 视频，从取景首帧（gen/first/<clip>.png）生成。
#         视频一律从第 0 帧用起（inp=0）；视频生成后按 cadence 量出的结果再逐镜重排或改 inp。
def _re(start, clip=None, plate=None, drop=()):
    sh=SHOTS[at(start)]
    for k in drop:sh.pop(k,None)
    if clip is not None:sh['kind']='video';sh['clip']=clip;sh['inp']=0
    if plate is not None:sh['plate']=plate
# --- 原片就是视频的镜头：只把 inp 归零（原片的 inp 是按原片段挑的起始帧）---
for k in (0,55,80,105,179,191,266,376,477):SHOTS[at(k)]['inp']=0
# --- 原片的逐帧镜头（视频 + 重排）改成直接用视频 ---
_re(130,clip='v5_zharan',   plate='plates9/ind2_zharan',drop=('src','first','dy'))   # 镜 5 扎染布（用户选的方案 B）
_re(155,clip='v6_qianli',   plate='plates7/qianli',     drop=('src','first','dy'))   # 镜 6 千里江山图
_re(167,clip='v7_type',                                drop=('src','first','dy'))   # 镜 7 活字字盘
_re(216,clip='v11_horse',                              drop=('src','first','dy'))   # 镜 11 画像砖驿马
_re(279,clip='v16_fast',                               drop=('src','first','dy'))   # 镜 16 天眼 FAST
_re(390,clip='v24_umbrella',                           drop=('src','first','dy'))   # 镜 24 油纸伞
# --- 原片的代码动画和 Blender 镜头改成 Muse 视频 ---
_re(254,clip='v14_gong')                                                            # 镜 14 铜锣（原 strike）
_re(328,clip='v20_qinghua',plate='qinghua_dish',drop=('src',))                     # 镜 20 青花盘（原 blender）
_re(353,clip='v21_ink')                                                             # 镜 21 墨（原 ink）
_re(365,clip='v22_bridge')                                                          # 镜 22 夜景大桥（原 trails）
_re(401,clip='v25_thermal',plate='thermal')                                         # 镜 25 热像（原 heat）
_re(413,clip='v26_tiehua')                                                          # 镜 26 打铁花（原 tiehua）
_re(430,drop=('clip','inp')); SHOTS[at(430)]['kind']='still'; SHOTS[at(430)]['push']=.03  # 镜 28 舞龙（确认方案：5帧改静帧缓推）
_re(451,drop=('clip','inp')); SHOTS[at(451)]['kind']='still'; SHOTS[at(451)]['push']=.03  # 镜 32 小笼包（确认方案：5帧改静帧缓推）
_re(466,clip='v35_tiangong',plate='tiangong')                                       # 镜 35 天宫（原 orbit）
# --- 静帧：镜 18 改用 Muse 出的白描线稿；镜 10 用本版的手工图（gen/first_r1.py 生成）---
_re(316,plate='plates6/s17_armillary_line',drop=('src',))                          # 镜 18 浑仪线稿（原 drawing）
SHOTS[at(316)]['kind']='still'
# --- 取景参数（新底图量出来再改）---

# 2026-12-11 两镜重做（用户要求「第一镜优化」「斜拉桥优化」，按原片构图重出底图）：
# 镜 22：改成斜拉桥夜景，桥面灯带的弧顶居中（lock: v≈0.50, 0.534），原来为夜景车灯版设的 xv=.72 去掉，回到默认取景。
# 镜 1：弧顶回到 48.7% 高，弧比原片圆（底图 sag .231，原片 .176）。目标屏弧设 .22 → 取景 0.98×（几乎不裁），
#       月亮直径约为画高 0.45（原片 0.41），屏弧 0.220（原片 0.163）。按原片默认 sag .16 / smax 1.15 会放大 1.15×、月亮 0.53、屏弧 0.188。
# 镜 22 取景 1.20×，屏弧 0.071（原片 1.30×、0.054）。
SHOTS[at(0)]['sag']=.22


# 字幕对比度精修（暗夜/深底上显式用米白字，避免深字贴暗底）
SHOTS[at(413)]['ink'] = 'light'   # 镜 26 打铁花：暗夜金星背景用米白 discover
SHOTS[at(451)]['ink'] = 'light'   # 镜 32 小笼包：暗青绿蒸汽背景用米白 discover

def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
# --- 视频取回后由 fetch_and_qa_clips.py 量出的每镜起点（gen/video/inp.json：{clip: 首用帧号}）---
from pathlib import Path as _P
import json as _json
_inp_f = _P(__file__).resolve().parent / 'gen' / 'video' / 'inp.json'
if _inp_f.exists():
    _INP = _json.loads(_inp_f.read_text(encoding='utf-8'))
    for _s in SHOTS:
        if _s.get('kind') == 'video' and _s.get('clip') in _INP:
            _s['inp'] = int(_INP[_s['clip']])
