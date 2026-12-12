"""《China》复刻（Muse 版）的首帧。照 gen/first98.py 的做法，但读 cut_r1（本版剪辑表），不调色。
    python first_r1.py [镜号 ...]        不带参数 = 全部 36 镜
1. 手工图：plates9/jade4_b_framed.png（镜 10 玉璧：下移补黑），做完重新锁弧并写回 lock.json
2. 视频镜头的首帧 -> gen/first/<clip>.png
     取景：v5b.framing（放大 + 平移），弧顶落到 50.5%，1920x1080
     原尺寸下移（镜 8、36）：不放大，整体下移 round((0.505 - yv) * H)，上方补天空，底部裁掉同样多，2048x1152
3. 全部 36 镜的取景样张 -> study/first-r1-1.jpg（镜 1-12）、-2.jpg（13-24）、-3.jpg（25-36）
   每格：黄线 = 屏幕上的弧，品红点 = 弧顶，白色刻度 = 50.5%。"""
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
_a = sys.argv; sys.argv = [sys.argv[0]]
import numpy as np, cv2 as cv
import cut_r1
sys.modules['cut_v9'] = cut_r1                       # v9、v8、v5b 从这里拿到本版剪辑表
import v9, v5b, v6, lock
sys.argv = _a
W, H, CY = v5b.W, v5b.H, v5b.CY
SHIFT = (8, 36)                                      # 原尺寸下移的镜头
TW, TH = 640, 360


def hand_jade():
    """镜 10：玉璧下移补黑，做成 plates9/jade4_b_framed.png，再重新锁弧。"""
    name, out = 'plates9/jade4_b', 'plates9/jade4_b_framed'
    img = v5b.to8(v6.raw(name)); ph, pw = img.shape[:2]
    yv = lock.vertex(v5b.LOCK[name]['arc'])[1]; dy = int(round((lock.LINE - yv) * ph))
    framed = np.zeros_like(img); framed[dy:] = img[:ph - dy]
    cv.imwrite(str(ROOT / (out + '.png')), cv.cvtColor(framed, cv.COLOR_RGB2BGR))
    a = lock.detect(framed, *lock.HINT[out])
    lk = json.loads((ROOT / 'lock.json').read_text(encoding='utf-8'))
    lk[out] = dict(arc=a, size=(pw, ph)); (ROOT / 'lock.json').write_text(json.dumps(lk, indent=1))
    v5b.LOCK[out] = lk[out]
    print(f'手工图 {out}: 下移 {dy} px，重新锁到的弧顶 {lock.vertex(a)[1]:.3f}')


def extend_top(img, dy):
    """上方补 dy 行天空：复制顶行，再对补出区及其下方一小段做高斯模糊，和原图羽化衔接。img: RGB uint8。"""
    ph, pw = img.shape[:2]
    out = np.empty((ph + dy, pw, 3), np.uint8); out[dy:] = img; out[:dy] = img[0][None]
    feather = min(64, dy); zone = dy + feather; k = max(3, int(dy * 1.5) | 1)
    blurred = cv.GaussianBlur(out[:zone], (k, k), 0)
    m = np.ones((zone, 1, 1), np.float32); m[dy:] = np.linspace(1, 0, feather)[:, None, None]
    out[:zone] = np.clip(blurred * m + out[:zone] * (1 - m) + .5, 0, 255).astype(np.uint8)
    return out[:ph]


def framed(sh):
    M, arc, info = v5b.framing(sh)
    flag = cv.INTER_AREA if info['scale'] < 1 else cv.INTER_CUBIC
    return cv.warpAffine(v6.raw(sh['plate']), M, (W, H), flags=flag, borderMode=cv.BORDER_REFLECT), arc, info


def main():
    want = set(map(int, sys.argv[1:])) or set(range(1, 37))
    (ROOT / 'gen' / 'first').mkdir(parents=True, exist_ok=True)
    hand_jade()
    tiles = []
    for i, sh in enumerate(v5b.ROWS):
        n = i + 1; name = (sh.get('clip') or sh.get('plate') or '?').split('/')[-1]
        is_video = sh['kind'] == 'video'
        if n in SHIFT:
            plate = sh['plate']; u8 = v5b.to8(v6.raw(plate)); ph, pw = u8.shape[:2]
            a = v5b.LOCK[plate]['arc']; xv, yv = lock.vertex(a); dy = int(round((lock.LINE - yv) * ph))
            first = extend_top(u8, dy)
            if is_video and n in want:
                cv.imwrite(str(ROOT / 'gen' / 'first' / f"{sh['clip']}.png"), cv.cvtColor(first, cv.COLOR_RGB2BGR))
            t = cv.resize(first, (TW, TH), interpolation=cv.INTER_AREA)
            u = np.linspace(-1, 1, TW); ys = ((a['c'] + a['t'] * u + a['s'] * u * u) * ph + dy) / ph * TH
            yv0 = (yv * ph + dy) / ph; note = f'下移 {dy}px'
        else:
            img, arc, info = framed(sh)
            if is_video and n in want:
                cv.imwrite(str(ROOT / 'gen' / 'first' / f"{sh['clip']}.png"), cv.cvtColor(v5b.to8(img), cv.COLOR_RGB2BGR))
            t = cv.resize(v5b.to8(img), (TW, TH), interpolation=cv.INTER_AREA)
            ys = arc(np.arange(TW) * (W / TW)) / H * TH
            xv = sh.get('xv', .5); yv0 = float(arc(np.float32([xv * W]))[0]) / H; note = f"放大 {info['scale']:.2f}x"
        yl = round(CY / H * TH)
        cv.line(t, (0, yl), (TW, yl), (255, 255, 255), 1, cv.LINE_AA)
        cv.line(t, (0, yl), (14, yl), (255, 255, 0), 3, cv.LINE_AA)
        cv.polylines(t, [np.stack([np.arange(TW), ys], 1).astype(np.int32)], False, (255, 230, 0), 2, cv.LINE_AA)
        cv.circle(t, (int(xv * TW), int(round(yv0 * TH))), 5, (255, 0, 255), -1, cv.LINE_AA)
        label = f"{n} {name}  {note}  crest {yv0:.3f}"
        cv.rectangle(t, (0, 0), (min(TW, 12 + int(len(label) * 7.3)), 19), (0, 0, 0), -1)
        cv.putText(t, label, (5, 14), cv.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv.LINE_AA)
        tiles.append(t)
        print(f"镜{n:>2} {sh['kind']:6} {name:16} {note:10} 弧顶 y/H={yv0:.3f}  x/W={xv:.2f}")
    for p in range(3):
        chunk = tiles[p * 12:(p + 1) * 12]
        rows = [np.hstack(chunk[r * 4:(r + 1) * 4]) for r in range(3)]
        cv.imwrite(str(ROOT / 'study' / f'first-r1-{p + 1}.jpg'), cv.cvtColor(np.vstack(rows), cv.COLOR_RGB2BGR), [cv.IMWRITE_JPEG_QUALITY, 88])
    print('首帧 ->', ROOT / 'gen' / 'first', '| 样张 -> study/first-r1-1/2/3.jpg')


if __name__ == '__main__':
    main()