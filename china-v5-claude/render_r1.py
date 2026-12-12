# -*- coding: utf-8 -*-
"""render_r1.py — 《China》复刻（Muse 版）的渲染入口：v98 的全部机制 + 视频镜弧线锁定（stab_r1）。
    python render_r1.py --cut cut_r1 --sheet 179 185 190      -> study/v98-sheet.jpg
    python render_r1.py --cut cut_r1 --name r1                -> out/r1-silent.mp4 + timeline-r1.json
原文件（v98.py / v6.py / cut_v915.py …）不改：这里只在导入 v98 之后，把 v6.clip_frame 换成带校正的版本。"""
import sys, json, subprocess, importlib
from functools import lru_cache
from pathlib import Path
sys.dont_write_bytecode = True
cut = importlib.import_module(sys.argv[sys.argv.index('--cut') + 1] if '--cut' in sys.argv else 'cut_r1')
sys.modules['cut_v9'] = cut                   # v9 reads cut_v9
_argv = sys.argv; sys.argv = [sys.argv[0]]
import v9, v7, v5b, v6, stab_r1 as stab, v98
sys.argv = _argv
import numpy as np, cv2 as cv
from v5b import W, H, to8
ROOT = Path(__file__).resolve().parent
_orig = v6.clip_frame
stab._orig_clip_frame = _orig          # 先把原函数交给 stab，再打补丁（否则 arcs 量测会调到校正版自己，形成递归）
ROWS = {r['clip']: r for r in v5b.ROWS if r.get('kind') == 'video' and r.get('clip')}
@lru_cache(maxsize=8)
def clip_frame(name, j):
    img = _orig(name, j)
    sh = ROWS.get(name)
    if sh is None: return img
    r0 = sh['inp'] if sh.get('inp') is not None else 0
    M = stab.matrix(name, r0, sh['frames'], j)
    return img if M is None else cv.warpAffine(img, M, (W, H), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REFLECT)
v6.clip_frame = clip_frame
frame = v98.frame

def main():
    a = sys.argv[1:]
    if '--sheet' in a:
        ks = [int(x) for x in a[a.index('--sheet') + 1:] if x.isdigit()]; tiles = []
        for n, k in enumerate(ks):
            if n and v5b.shot_of(k) != v5b.shot_of(ks[n - 1]): v98.drop_caches()
            t = cv.resize(to8(frame(k)), (640, 360), interpolation=cv.INTER_AREA)
            cv.line(t, (0, 182), (640, 182), (255, 255, 0), 2)
            cv.putText(t, str(k), (8, 22), cv.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 0), 2); tiles.append(t)
        while len(tiles) % 3: tiles.append(np.zeros_like(tiles[0]))
        cv.imwrite(str(ROOT / 'study' / 'v98-sheet.jpg'), cv.cvtColor(np.vstack([np.hstack(tiles[n:n + 3]) for n in range(0, len(tiles), 3)]), cv.COLOR_RGB2BGR), [cv.IMWRITE_JPEG_QUALITY, 88])
    else:
        name = a[a.index('--name') + 1] if '--name' in a else 'r1'; path = ROOT / 'out' / f'{name}-silent.mp4'
        cmd = ['ffmpeg', '-v', 'error', '-y', '-nostdin', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-framerate', '24', '-i', 'pipe:0', '-an',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,setsar=1', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', str(path)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        starts = {r['start'] for r in v5b.ROWS}
        for k in range(cut.START, cut.END):
            if k in starts: v98.drop_caches()
            p.stdin.write(to8(frame(k)).tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError('encoder failed')
        info = [dict(r, framing=v5b.framing(r)[2] if 'plate' in r else None) for r in v5b.ROWS]
        (ROOT / f'timeline-{name}.json').write_text(json.dumps(dict(fps=24, frames=[cut.START, cut.END], line=v5b.lock.LINE, shots=info), ensure_ascii=False, indent=1) + '\n')
        plans = {}
        for c, sh in ROWS.items():
            r0 = sh['inp'] if sh.get('inp') is not None else 0
            P = stab.plan(c, r0, sh['frames'])
            plans[c] = {k: v for k, v in P.items() if k in ('r0', 'n', 'dev_y', 'dev_x', 'mode', 'on', 'z', 'sigma_range')}
        (ROOT / f'timeline-{name}-stab.json').write_text(json.dumps(plans, ensure_ascii=False, indent=1) + '\n')
        print('rendered', path, path.stat().st_size, '| stab plans:', sum(1 for v in plans.values() if v['on']), '/', len(plans))

if __name__ == '__main__':
    main()
