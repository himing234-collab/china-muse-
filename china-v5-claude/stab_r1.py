# -*- coding: utf-8 -*-
"""stab_r1.py — 视频镜的「弧线锁定」（Muse 版新增，原渲染器不改）。
Muse 图生视频不是真锁定机位：会在几秒里缓慢推近/平移，合成后弧顶相对共享弧线漂移（实测镜 8 黄山 12 帧内上移 4.45% 画高）。
本模块对每条视频在合成坐标系里逐帧量弧顶（analysis/measure.arc），求一个把「第 j 帧的弧」映回「该镜首帧的弧」的
相似变换（缩放 σ + 平移 a,b），按时间做稳健多项式平滑，再前置一个最小变焦 z 保证画面盖满。
render_r1.py 用它包住 v6.clip_frame；锣面自身震动这类（配置 off）不校正。
数据：gen/video/stab/<clip>.json（逐帧读数）；配置：gen/video/stab_r1.json（{"<clip>": {"mode": "auto"|"on"|"off"}}）。"""
import json, sys
from functools import lru_cache
from pathlib import Path
import numpy as np, cv2 as cv

ROOT = Path(__file__).resolve().parent
AW, AH = 480, 270                 # measure.arc 的分析尺寸（合成帧 1920x1080 的 1/4）
S = 4.0                           # 分析坐标 -> 合成坐标
CFG_P = ROOT / 'gen' / 'video' / 'stab_r1.json'
CACHE = ROOT / 'gen' / 'video' / 'stab'
THRESH_Y, THRESH_X = 0.012, 0.005  # 弧顶纵向/横向漂移阈值（画高/画宽比例）；超过才校正

_measure = None
_orig_clip_frame = None

def _m():
    global _measure
    if _measure is None:
        sys.path.insert(0, str(ROOT / 'analysis'))
        import measure
        measure.CREST = np.arange(int(.38 * AH), int(.64 * AH))
        _measure = measure
    return _measure

def cfg():
    return json.loads(CFG_P.read_text(encoding='utf-8')) if CFG_P.exists() else {}

def _clip(j, clip):
    global _orig_clip_frame
    if _orig_clip_frame is None:
        import v6
        _orig_clip_frame = v6.clip_frame          # 必须在 render_r1 打补丁之前捕获
    return _orig_clip_frame(clip, j)

@lru_cache(maxsize=32)
def arcs(clip):
    """逐帧弧顶读数（在合成的视频帧上量）。返回 list[dict]。"""
    f = CACHE / f'{clip}.json'
    mp4 = ROOT / 'gen' / 'video' / f'{clip}.mp4'
    sig = f'{mp4.stat().st_size}:{int(mp4.stat().st_mtime)}'
    if f.exists():
        d = json.loads(f.read_text(encoding='utf-8'))
        if d.get('sig') == sig: return d['arcs']
    m = _m()
    N = _frames_count(clip)
    out = []
    for j in range(N):
        a = m.arc(cv.resize((np.clip(_clip(j, clip), 0, 1) * 255).astype(np.uint8)[:, :, ::-1], (AW, AH), interpolation=cv.INTER_AREA))
        out.append({k: float(a[k]) for k in ('crest', 'sag', 'tilt', 'vertex_x', 'vertex_y', 'support')})
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dict(sig=sig, arcs=out)), encoding='utf-8')
    return out

@lru_cache(maxsize=32)
def _frames_count(clip):
    cap = cv.VideoCapture(str(ROOT / 'gen' / 'video' / f'{clip}.mp4'))
    n = 0
    while True:
        ok, _ = cap.read()
        if not ok: break
        n += 1
    cap.release()
    return n

def _fit(A, r0, n):
    """返回 (sigma[], a[], b[]) 逐帧原始解，窗口取 [r0-n, r0+2n)。"""
    a0 = A[r0]
    c0, t0, s0 = a0['crest'] * AH, a0['tilt'] * AH, a0['sag'] * AH
    us = np.linspace(-.6, .6, 13)
    xs = (us + 1) / 2 * (AW - 1)
    y0 = c0 + t0 * us + s0 * us ** 2
    d0 = t0 + 2 * s0 * us
    k = 2 * d0 / (AW - 1)
    lo, hi = max(0, r0 - n), min(len(A), r0 + 2 * n)
    raw = []
    for j in range(lo, hi):
        aj = A[j]
        cj, tj, sj = aj['crest'] * AH, aj['tilt'] * AH, aj['sag'] * AH
        yj = cj + tj * us + sj * us ** 2
        M = np.column_stack([yj - k * xs, -k, np.ones_like(us)])
        rhs = y0 - k * xs
        sol, *_ = np.linalg.lstsq(M, rhs, rcond=None)
        raw.append((j, float(sol[0]), float(sol[1]), float(sol[2]), float(aj['support'])))
    return raw

def _robust_poly(xs, ys, ws, deg):
    xs, ys, ws = np.asarray(xs, float), np.asarray(ys, float), np.asarray(ws, float)
    w = ws.copy()
    deg = int(min(deg, max(1, len(xs) - 2)))
    for _ in range(4):
        p, *_ = np.linalg.lstsq(np.column_stack([xs ** d for d in range(deg, -1, -1)]) * w[:, None], ys * w, rcond=None)
        r = np.abs(np.polyval(p, xs) - ys)
        mad = np.median(r) + 1e-6
        w = ws * np.clip(1.5 * mad / np.maximum(r, 1e-6), 0, 1) * (r < 4 * mad + 1.02)
    return p

_PLANS = {}
YT = (AH - AW / 2.39) / 2          # 成片 2.39:1 遮幅后，上下各裁掉这么多（分析像素）：这部分的黑边/镜像看不到

def _covers(sig, a, b, kap, xv0, yv0):
    k = sig * kap; tx = kap * a + (1 - kap) * xv0; ty = kap * b + (1 - kap) * yv0
    return k > 0 and tx <= 0 and AW - tx <= k * AW and ty <= YT and AH - YT - ty <= k * AH

def plan(clip, r0, n):
    """r0 = 该镜首用的视频帧号，n = 该镜帧数。返回 dict：on/off 及校正参数。"""
    key = (clip, r0, n)
    if key in _PLANS: return _PLANS[key]
    A = arcs(clip)
    N = len(A)
    n = max(1, min(n, N - r0))
    seg = A[r0:r0 + n]
    vy = np.array([a['vertex_y'] for a in seg]); vx = np.array([a['vertex_x'] for a in seg])
    dev_y = float(np.max(np.abs(vy - vy[0]))); dev_x = float(np.max(np.abs(vx - vx[0])))
    d = np.diff(vy)
    mono = bool(len(d)) and float(np.mean(np.sign(d) == np.sign(d[int(np.argmax(np.abs(d)))]))) >= .8
    mode = cfg().get(clip, {}).get('mode', 'auto')
    on = (mode == 'on') or (mode == 'auto' and ((dev_y > THRESH_Y and mono) or dev_x > THRESH_X))
    P = dict(clip=clip, r0=r0, n=n, dev_y=round(dev_y, 4), dev_x=round(dev_x, 4), mono=mono, mode=mode, on=on)
    if on:
        raw = _fit(A, r0, n)
        tj = np.array([r[0] for r in raw], float); ws = np.array([max(r[4], 1e-3) for r in raw])
        deg = 2 if len(raw) < 40 else 3
        ps = _robust_poly(tj, [r[1] for r in raw], ws, deg)
        pa = _robust_poly(tj, [r[2] for r in raw], ws, deg)
        pb = _robust_poly(tj, [r[3] for r in raw], ws, deg)
        js = np.arange(r0, r0 + n)
        sig = np.polyval(ps, js)
        xv0, yv0 = A[r0]['vertex_x'] * (AW - 1), A[r0]['vertex_y'] * AH
        # 以「推得最近的那一帧」为尺度基准：所有帧只放大不缩小 → κ ≥ 1/min σ
        kap = 1.0 / max(float(sig.min()), .2)
        vals = [(float(np.polyval(ps, j)), float(np.polyval(pa, j)), float(np.polyval(pb, j))) for j in js]
        while kap < 1.6 and not all(_covers(sg, a, b, kap, xv0, yv0) for sg, a, b in vals):
            kap *= 1.004
        P.update(ps=ps.tolist(), pa=pa.tolist(), pb=pb.tolist(), x0=float(xv0), y0=float(yv0), kappa=round(kap, 4),
                 sigma_range=[round(float(sig.min()), 4), round(float(sig.max()), 4)],
                 zoom_first=round(kap, 4), zoom_last=round(kap * float(sig[-1]), 4))
    _PLANS[key] = P
    return P

def matrix(clip, r0, n, j):
    """合成坐标下第 j 帧的 2x3 校正矩阵；不校正时返回 None。参考帧本身也会被放大 κ（把弧顶钉在原位）。"""
    P = plan(clip, r0, n)
    if not P['on']: return None
    sg = float(np.polyval(P['ps'], j)); a = float(np.polyval(P['pa'], j)); b = float(np.polyval(P['pb'], j))
    kap = P['kappa']; k = sg * kap
    tx = S * (kap * a + (1 - kap) * P['x0']); ty = S * (kap * b + (1 - kap) * P['y0'])
    return np.float32([[k, 0, tx], [0, k, ty]])

def drop():
    _PLANS.clear()
