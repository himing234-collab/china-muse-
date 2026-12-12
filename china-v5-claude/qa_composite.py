# -*- coding: utf-8 -*-
"""qa_composite.py — 在合成后的成片画面上量每个视频镜的弧顶稳定性，并出带共享弧线的样张。
在 china-v5-claude 下运行：python qa_composite.py 8 14 [镜号…]（不带参数 = 全部视频镜）"""
import sys, json, importlib
from pathlib import Path
sys.dont_write_bytecode = True
sys.argv = [sys.argv[0], '--cut', 'cut_r1'] + sys.argv[1:]
import render_r1 as R          # 导入即完成 v6.clip_frame 的弧线锁定补丁
import numpy as np, cv2 as cv
import v5b, v98, stab_r1 as stab
from v5b import to8
ROOT = Path(__file__).resolve().parent
m = stab._m()
ROWS = {r['shot']: r for r in v5b.ROWS}
want = [int(a) for a in sys.argv[3:] if a.isdigit()] or sorted(r['shot'] for r in v5b.ROWS if r.get('kind') == 'video')
tiles = []
for shot in want:
    r = ROWS[shot]
    v98.drop_caches()
    ys = []
    for k in range(r['start'], r['end']):
        a = m.arc(cv.resize(to8(R.frame(k))[:, :, ::-1], (stab.AW, stab.AH), interpolation=cv.INTER_AREA))
        ys.append(float(a['vertex_y']))
    dev = max(abs(y - ys[0]) for y in ys)
    r0 = r['inp'] if r.get('inp') is not None else 0
    P = stab.plan(r['clip'], r0, r['frames'])
    print(f"镜{shot:>2} {r.get('plate') or r['clip']:<22} frames={r['frames']:>2} inp={r0} | 弧顶 y: 首 {ys[0]:.4f} 末 {ys[-1]:.4f} 最大偏差 {dev:.4f} | "
          f"stab={'ON ' if P['on'] else 'off'} 原始漂移 y{P['dev_y']} x{P['dev_x']} z={P.get('z')} σ={P.get('sigma_range')}", flush=True)
    for k in np.linspace(r['start'], r['end'] - 1, min(4, r['frames'])).astype(int):
        t = cv.resize(to8(R.frame(k))[:, :, ::-1], (480, 270), interpolation=cv.INTER_AREA)
        cv.line(t, (0, round(.505 * 270)), (480, round(.505 * 270)), (0, 255, 255), 1)
        cv.putText(t, f'{shot} k{k}', (6, 18), cv.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 1, cv.LINE_AA)
        tiles.append(t)
    (ROOT / 'study').mkdir(exist_ok=True)
if tiles:
    cv.imwrite(str(ROOT / 'study' / 'qa-composite.jpg'), np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles) - len(tiles) % 4, 4)]), [cv.IMWRITE_JPEG_QUALITY, 88])
    print('sheet ->', ROOT / 'study' / 'qa-composite.jpg')
