# -*- coding: utf-8 -*-
"""《China》复刻·Muse 版 —— 24s 国乐配乐 + 拟音母带（纯程序化合成，无外部音频素材）

python build_muse_score.py [--events PATH] [--orig MP4] [--out-dir DIR]

输出（默认 D:/AI产出/Muse/China复刻/audio/）:
  china_muse_score_v1.wav        完整版（配乐+拟音），loudnorm I=-14.8, TP<=-1.3
  china_muse_music_v1.wav        纯音乐版（无拟音总线）
  china_muse_score_v1_16bit.wav  完整版 16-bit 冗余档
  china_orig_audio.wav           原片参考音轨（从 China-V9.14.mp4 只读抽取）

合成手段（numpy/scipy）:
  堂鼓 = 圆膜模态群(10 模态) + 音高俯冲 + 鼓槌木击噪声 + 壳体早反射 + tanh 饱和
  京剧锣/小锣/齐奏 = 16 非谐金属模态 + 音高下弯/FM 晃动 + 高模态闪烁颤音 + 金属刷击瞬态
  编钟 = 青铜双音模态(主音+弱三度+倍频) + 木槌软击 + 双峰慢拍
  古琴/琵琶 = Karplus-Strong 阻尼弹拨 + 拨片位置梳状 + 琴箱共振峰
  笙床 = 12 谐波自由簧 + 鼻音共振峰 + 气声底噪 + 8→18s 亮度渐开 + 立体声微失谐
  青衣/京胡 = 谐波叠加弓弦 + 5.5Hz 揉弦 + 滑音 portamento + 弓噪 + 共振峰链
  Sub = E1→A1→B1 连续相位滑音(30ms) + 八分余弦涌动(6dB)
  空间 = 每总线独立噪声 IR 卷积混响；混音链 = 呼吸闪避 → 680Hz 挖槽 → 19.875s/477帧 24ms 斩停 → hit 总线 → loudnorm/alimiter 迭代

时间基准: 原片音频事件.json 的 design 数组(K27, 90 事件) + 116.1→124→137 BPM 节拍网格
"""
from __future__ import annotations
import argparse
import json
import re
import subprocess as sp
from pathlib import Path

import numpy as np
from scipy import signal

# ---------------------------------------------------------------- 基准常量
RATE = 48000
FPS = 24
DUR = 24.0
N = int(RATE * DUR)
T = np.arange(N) / RATE
TITLE_F = 477
TITLE = TITLE_F / FPS                      # 19.875 s
FF = "ffmpeg"

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_EVENTS = _REPO_ROOT / "docs" / "data" / "orig-audio-events.json"
DEFAULT_ORIG = _REPO_ROOT / "china-v5-claude" / "dl" / "China-V9.14.mp4"
DEFAULT_OUT = Path(__file__).resolve().parent / "out"
DEFAULT_WORK = Path(__file__).resolve().parent

# 节拍网格（与 score_v11 的 beat() 一致: 116.1 BPM -> 124 -> 137, 片名 = 拍 39）
QUARTER = 12.4 / FPS
BEAT0 = 5.8 / FPS

def beat(n: float) -> float:
    if n < 30:
        return BEAT0 + n * QUARTER
    if n < 34:
        return (378 + (n - 30) * 11.6) / FPS
    return (424.4 + (n - 34) * 10.52) / FPS

E1, A1, B1 = 41.203, 55.000, 61.735        # Sub 低音链
C5 = 523.251

# ---------------------------------------------------------------- 基础 DSP
def amp(db):
    return 10.0 ** (np.asarray(db, dtype=float) / 20.0)

def lowpass(x, hz, order=3):
    return signal.sosfilt(signal.butter(order, hz, fs=RATE, output="sos"), x, axis=0)

def highpass(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, hz, "high", fs=RATE, output="sos"), x, axis=0)

def bandpass(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=RATE, output="sos"), x, axis=0)

def peakeq(x, f0, gain_db, q=1.0):
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / RATE
    al = np.sin(w0) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w0), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w0), 1 - al / A])
    return signal.lfilter(b / a[0], a / a[0], x, axis=0)

def env_curve(nodes):
    """[(t, db), ...] -> (N,1) 线性增益曲线"""
    ts = [p[0] for p in nodes]
    vs = [p[1] for p in nodes]
    return amp(np.interp(T, ts, vs))[:, None]

def stroke_env(t, nodes, edge=0.02):
    """单次击点上的总线包络取值（线性 dB 插值）"""
    return amp(float(np.interp(t, [p[0] for p in nodes], [p[1] for p in nodes])))

def window(t0, t1, edge=0.10):
    """余弦边沿窗: t0 前 0, [t0,t1] 内 1, t1 后 0"""
    up = np.clip((T - (t0 - edge)) / edge, 0, 1)
    up = 0.5 - 0.5 * np.cos(np.pi * up)
    dn = np.clip((T - t1) / edge, 0, 1)
    dn = 0.5 + 0.5 * np.cos(np.pi * dn)
    return np.clip(up * dn, 0, 1)

def gate_tail(x, tail=0.06):
    """结尾 6.5% 平滑收口 + 开头 64 样本淡入，防爆音"""
    n = x.shape[0]
    k = max(1, min(int(tail * n), n // 2))
    x[-k:] *= np.linspace(1.0, 0.0, k)[:, None] ** 2
    fi = min(64, n)
    x[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    return x

def put(bus, t, x, db=0.0, pan=0.0, tail=0.06):
    """把音频片段放到总线 bus 的 t 秒处（帧量化由调用方决定），带声像与电平"""
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    x = x.astype(float).copy()
    gate_tail(x, tail)
    i = int(round(t * RATE))
    if i < 0 or i >= len(bus):
        return
    n = min(len(bus) - i, len(x))
    g = amp(db) * np.array([np.sqrt(max(0.0, 1 - pan)), np.sqrt(max(0.0, 1 + pan))])
    bus[i:i + n] += x[:n] * g

def stereo_room(src, decay, send, seed):
    """每声道独立噪声 IR（低通+指数衰减+23ms 预延迟）卷积混响"""
    rng = np.random.default_rng(seed)
    ir_len = int(RATE * decay * 7)
    tt = np.arange(ir_len) / RATE
    out = np.empty_like(src)
    for c in range(2):
        ir = rng.normal(size=ir_len)
        ir = lowpass(ir, 4600, 3) * np.exp(-tt / decay)
        ir[:int(RATE * 0.023)] = 0
        nrm = np.linalg.norm(ir) + 1e-12
        out[:, c] = signal.fftconvolve(src[:, c], ir * (send / nrm))[:len(src)]
    return out

def q24(t):
    return round(t * FPS) / FPS

def norm_peak(x):
    m = np.max(np.abs(x)) + 1e-12
    return x / m
# ---------------------------------------------------------------- 乐器合成
def tanggu(kind="large", seed=0):
    """堂鼓: 圆膜模态 + 音高俯冲 + 鼓槌木击 + 壳体早反射 + 软饱和。kind: large/deep/short"""
    rng = np.random.default_rng(seed)
    dur = {"large": 1.30, "deep": 1.55, "short": 0.30}[kind]
    n = int(dur * RATE)
    t = np.arange(n) / RATE
    if kind == "large":
        f0, drop, drop_t, lp_hz = 138.0, 1.30, 0.055, 6500
    elif kind == "deep":
        f0, drop, drop_t, lp_hz = 52.0, 1.90, 0.130, 120.0
    else:
        f0, drop, drop_t, lp_hz = 170.0, 1.25, 0.040, 5200
    mult = 1.0 + (drop - 1.0) * np.exp(-t / drop_t)
    out = np.zeros(n)
    ratios = np.array([1.0, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.957, 4.437])
    tscale = {"large": 1.25, "deep": 1.55, "short": 0.50}[kind]
    taus = np.array([0.42, 0.30, 0.22, 0.18, 0.15, 0.12, 0.10, 0.08, 0.06, 0.05]) * tscale
    amps = np.array([1.0, 0.62, 0.40, 0.30, 0.22, 0.16, 0.12, 0.09, 0.06, 0.04])
    for r, tau, a in zip(ratios, taus, amps):
        ph = 2 * np.pi * np.cumsum(f0 * r * mult) / RATE
        out += a * np.sin(ph) * np.exp(-t / tau)
    if kind == "deep":                       # 深膛额外低音俯冲 (95→52Hz)
        ph = 2 * np.pi * np.cumsum(52.0 * mult * 1.02) / RATE
        out += 0.9 * np.sin(ph) * np.exp(-t / 0.50)
    # 鼓槌木击瞬态
    cl = rng.normal(size=int(0.012 * RATE))
    cl = bandpass(cl, 900, 3800) * np.exp(-np.arange(cl.size) / (0.0018 * RATE))
    w = 0.55 if kind != "deep" else 0.10
    out[: cl.size] += w * cl
    # 鼓腔低频闷响
    th = rng.normal(size=int(0.035 * RATE))
    th = lowpass(th, 200, 2) * np.exp(-np.arange(th.size) / (0.010 * RATE))
    out[: th.size] += (0.7 if kind != "short" else 0.4) * th
    # 早反射（壳体）
    base = out.copy()
    for d, g in ((0.012, 0.26), (0.023, 0.18), (0.037, 0.12)):
        i = int(d * RATE)
        out[i:] += g * base[: n - i]
    out = np.tanh(1.45 * out)                # 膜的非线性饱和
    out = lowpass(out, lp_hz, 3)
    out = norm_peak(out)
    # 尾部自然收口
    fk = int(min(0.05 * n, n // 2))
    out[-fk:] *= np.linspace(1, 0, fk) ** 1.5
    return out

def opera_gong(kind="da", seed=0):
    """京剧锣族。kind: da(大锣,2.3s) / ring(画面锣长鸣,1.6s) / cang(齐奏中的闷锣,0.5s)
       tai(小锣,上滑,0.2s) —— 16 非谐模态 + 音高行为 + FM 晃动 + 闪烁颤音"""
    rng = np.random.default_rng(seed)
    conf = {
        "da":   dict(f0=196.0, dur=2.30, bend="down",  shimmer=3.5, modes=16, click=0.5),
        "ring": dict(f0=210.0, dur=1.60, bend="down",  shimmer=2.8, modes=14, click=0.6),
        "cang": dict(f0=165.0, dur=0.50, bend="down",  shimmer=1.2, modes=12, click=0.7),
        "tai":  dict(f0=640.0, dur=0.20, bend="up",    shimmer=0.6, modes=8,  click=0.8),
    }[kind]
    n = int(conf["dur"] * RATE)
    t = np.arange(n) / RATE
    f0 = conf["f0"]
    if conf["bend"] == "down":               # 大锣击后音高下弯
        fm = 1.0 + 0.10 * np.exp(-t / 0.09) - 0.05 * (1.0 - np.exp(-t / 0.60))
    else:                                    # 小锣音高上滑
        fm = 1.0 + 0.045 * (1.0 - np.exp(-t / 0.07))
    wob = 1.0 + 0.025 * np.exp(-t / 0.9) * np.sin(2 * np.pi * 6.5 * t + rng.uniform(0, 6.28))
    out = np.zeros(n)
    kmax = conf["modes"]
    ratios = np.array([1.0, 1.41, 1.93, 2.54, 3.01, 3.62, 4.18, 4.74, 5.42, 6.19,
                       7.08, 8.11, 9.31, 10.7, 12.4, 14.3])[:kmax]
    taus = conf["dur"] / 4.5 * (0.85 ** np.arange(kmax))
    amps = 1.0 / (np.arange(kmax) + 1.0) ** 0.85
    for k, (r, tau, a) in enumerate(zip(ratios, taus, amps)):
        ph = 2 * np.pi * np.cumsum(f0 * r * fm * wob) / RATE
        y = a * np.sin(ph) * np.exp(-t / tau)
        if k >= 8 and conf["shimmer"] > 0:   # 高模态闪烁颤音
            rate = 8.0 + 0.7 * k
            y *= 1.0 + 0.5 * np.exp(-t / conf["shimmer"]) * np.sin(2 * np.pi * rate * t + k)
        out += y
    ck = rng.normal(size=int(0.018 * RATE))
    ck = bandpass(ck, 2000, 6500) * np.exp(-np.arange(ck.size) / (0.004 * RATE))
    out[: ck.size] += conf["click"] * ck
    out = norm_peak(np.tanh(1.2 * out))
    return out

def cangm(seed=0):
    """「仓」齐奏 = 闷大锣 + 铙钹 + 鼓底, 0.5s"""
    rng = np.random.default_rng(seed)
    gong = opera_gong("cang", seed)
    n = int(0.5 * RATE)
    cym = rng.normal(size=n)
    cym = highpass(cym, 3500, 2) * np.exp(-np.arange(n) / (0.16 * RATE))
    cym = peakeq(cym, 7800, 3.0, 1.2)
    drum = tanggu("large", seed + 1)[:n] * np.exp(-np.arange(n) / (0.10 * RATE))
    y = 0.9 * gong[:n] + 0.55 * cym + 0.7 * drum
    return norm_peak(np.tanh(1.2 * y))

def small_tanggu(strong=True, seed=0):
    """京剧小堂鼓 (xds/xdw): 干、短、木质感"""
    rng = np.random.default_rng(seed)
    dur = 0.25
    n = int(dur * RATE)
    t = np.arange(n) / RATE
    f0 = 272.0 if strong else 250.0
    out = np.zeros(n)
    for r, tau, a in ((1.0, 0.055, 1.0), (2.32, 0.03, 0.5), (3.01, 0.02, 0.28), (4.05, 0.015, 0.16)):
        ph = 2 * np.pi * np.cumsum(f0 * r * (1 + 0.08 * np.exp(-t / 0.02))) / RATE
        out += a * np.sin(ph) * np.exp(-t / tau)
    cl = rng.normal(size=int(0.008 * RATE))
    cl = bandpass(cl, 1500, 5200) * np.exp(-np.arange(cl.size) / (0.0012 * RATE))
    out[: cl.size] += 0.65 * cl
    out = norm_peak(np.tanh(1.3 * out))
    if not strong:
        out *= 0.82
    return out

def sixteenth_tap(seed=0):
    """0.125s 十六分鼓刷填充（4 微击）"""
    rng = np.random.default_rng(seed)
    n = int(0.125 * RATE)
    out = np.zeros(n)
    for j, at in enumerate((0.0, 0.032, 0.063, 0.095)):
        m = int(at * RATE)
        ln = int(0.02 * RATE)
        cl = rng.normal(size=ln)
        cl = bandpass(cl, 1800, 6000) * np.exp(-np.arange(ln) / (0.002 * RATE))
        out[m: m + ln] += (0.5 ** j) * cl
    return norm_peak(out)

def ban_gu_click(seed=0):
    """梆鼓/板鼓干击（滚奏用）"""
    rng = np.random.default_rng(seed)
    n = int(0.03 * RATE)
    out = np.zeros(n)
    for r, tau, a in ((1.0, 0.006, 1.0), (2.7, 0.004, 0.4)):
        t = np.arange(n) / RATE
        ph = 2 * np.pi * np.cumsum(np.full(n, 820.0 * r)) / RATE
        out += a * np.sin(ph) * np.exp(-t / tau)
    cl = rng.normal(size=int(0.004 * RATE))
    cl = bandpass(cl, 2500, 7000) * np.exp(-np.arange(cl.size) / (0.0008 * RATE))
    out[: cl.size] += 0.7 * cl
    return norm_peak(out)

def bianzhong(f0, dur, seed=0):
    """青铜扁钟双音模态: 主音 + 弱三度 + 倍频 + 木槌软击 + 双峰慢拍"""
    rng = np.random.default_rng(seed)
    n = int(dur * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    comps = ((1.0, 1.0, 0.92), (1.19, 0.26, 0.72), (2.0, 0.17, 0.55),
             (2.67, 0.08, 0.40), (3.0, 0.05, 0.30))
    for r, a, tau in comps:
        ph1 = 2 * np.pi * f0 * r * 0.9992 * t
        ph2 = 2 * np.pi * f0 * r * 1.0008 * t
        out += a * 0.5 * (np.sin(ph1) + np.sin(ph2)) * np.exp(-t / tau)
    mlt = rng.normal(size=int(0.03 * RATE))
    mlt = lowpass(mlt, 900, 2) * np.exp(-np.arange(mlt.size) / (0.008 * RATE))
    out[: mlt.size] += 0.35 * mlt
    knock_n = int(0.012 * RATE)
    kn = rng.normal(size=knock_n)
    kn = bandpass(kn, 1200, 2400) * np.exp(-np.arange(knock_n) / (0.002 * RATE))
    out[: knock_n] += 0.10 * kn
    return norm_peak(out)

def karplus_strong(f0, dur, brightness=0.4, damp=0.996, seed=1, pick=0.28):
    """Karplus-Strong 阻尼弹拨（分块向量化）"""
    np_ = max(2, int(round(RATE / f0)))
    rng = np.random.default_rng(seed)
    exc = rng.uniform(-1, 1, np_)
    k = max(1, int(pick * np_))
    exc = exc - np.roll(exc, k)
    exc -= exc.mean()
    exc /= np.abs(exc).max() + 1e-12
    ns = int(dur * RATE)
    out = np.zeros(ns)
    buf = exc.copy()
    a = 0.28 + 0.62 * (1.0 - brightness)
    pos = 0
    while pos < ns:
        m = min(np_, ns - pos)
        nxt = 0.5 * (buf + np.roll(buf, -1))
        low = a * nxt + (1 - a) * buf
        chunk = damp * low
        out[pos: pos + m] = buf[:m]
        buf = np.roll(chunk, -m)
        pos += m
    return norm_peak(out)

def qin_note(dur=1.6, seed=1):
    """古琴: KS 低亮度 + 琴箱共振 + 拨片轻噪"""
    y = karplus_strong(82.407, dur, brightness=0.16, damp=0.9982, seed=seed, pick=0.32)
    y = peakeq(y, 110, 4.0, 1.4)
    y = peakeq(y, 220, 3.0, 1.8)
    y = peakeq(y, 392, 2.2, 2.2)
    rng = np.random.default_rng(seed + 5)
    pk = rng.normal(size=int(0.004 * RATE))
    pk = lowpass(pk, 3000, 2) * np.exp(-np.arange(pk.size) / (0.0008 * RATE))
    y[: pk.size] += 0.10 * pk
    y = lowpass(y, 4200, 2)
    return norm_peak(y)

def pipa_pluck(f0, dur=0.5, seed=1):
    """琵琶拨: 亮 KS + 轮指密度由调用方控制"""
    y = karplus_strong(f0, dur, brightness=0.62, damp=0.9942, seed=seed, pick=0.18)
    y = peakeq(y, 2500, 2.0, 1.2)
    return norm_peak(y)
def sheng_bed():
    """笙和声床: E-B-F#-G# 自由簧和弦 + 鼻音共振峰 + 气声 + 8→18s 渐亮 + 立体声微失谐"""
    notes = (329.63, 493.88, 369.99, 415.30)   # E4 B4 F#4 G#4（A 宫上）
    outL = np.zeros(N); outR = np.zeros(N)
    for vi, f in enumerate(notes):
        for side, det in ((outL, -0.0011), (outR, +0.0011)):
            ph = 2 * np.pi * f * (1 + det) * T
            v = np.zeros(N)
            for k in range(1, 13):
                a = (1.0 / k ** 0.75) * (1.0 if k % 2 else 0.82)
                v += a * np.sin(k * ph + 0.31 * k)
            v *= 1.0 + 0.10 * np.sin(2 * np.pi * 0.22 * T + vi * 1.3)   # 呼吸涌动
            side += v
    rng = np.random.default_rng(21)
    airL = rng.normal(size=N); airR = rng.normal(size=N)
    airL = bandpass(airL, 500, 2500) * 0.045
    airR = bandpass(airR, 500, 2500) * 0.045
    air_am = 1.0 + 0.35 * np.sin(2 * np.pi * 0.22 * T + 0.9)
    out = np.stack([outL + airL * air_am, outR + airR * air_am], axis=1)
    # 笙簧共振峰（鼻音感）
    out = peakeq(out, 1150, 5.0, 1.5)
    out = peakeq(out, 2900, 4.0, 2.0)
    # 8→18s 高频渐开（亮度交叉淡化）
    dark = lowpass(out, 2600, 3)
    w = np.clip((T - 8.0) / 10.0, 0, 1)[:, None]
    out = dark * (1 - w) + out * w
    return norm_peak(out)

PENTA = dict(A4=440.0, B4=493.88, C5s=554.37, E5=659.26, F5s=739.99, A5=880.0, E4=329.63, F4s=369.99, C5=523.25, D5=587.33)

def bowed_note(dur, f_from, f_to, vib_c=30, vib_hz=5.5, kmax=18, release=0.18, seed=0):
    """弓弦单音: 滑音 portamento(75ms) + 揉弦(5.5Hz 渐入) + 谐波叠加 + 弓噪"""
    rng = np.random.default_rng(seed)
    n = max(64, int(dur * RATE))
    tt = np.arange(n) / RATE
    glide = 1.0 - np.exp(-tt / 0.075)
    f = f_from + (f_to - f_from) * glide
    vib_amt = np.minimum(tt / 0.35, 1.0)
    f = f * (1.0 + (2 ** (vib_c / 1200) - 1.0) * vib_amt * np.sin(2 * np.pi * vib_hz * tt + 0.7))
    ph = 2 * np.pi * np.cumsum(f) / RATE
    y = np.zeros(n)
    for k in range(1, kmax + 1):
        a = (1.0 / k ** 0.85) * np.exp(-((k / kmax) ** 2) * 1.2)
        y += a * np.sin(k * ph + 0.13 * k)
    at = min(0.06, dur * 0.3)
    env = np.ones(n)
    ia = max(1, int(at * RATE)); env[:ia] = 0.5 - 0.5 * np.cos(np.pi * np.arange(ia) / ia)
    ir = min(max(1, int(release * RATE)), n // 2); env[-ir:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(ir) / ir)
    nz = rng.normal(size=n)
    nz = bandpass(nz, 1200, 4200) * 0.05
    y = (y + nz) * env
    return y, n

def bowed_phrase(t0, seg_notes, level_db, pan=0.0, instrument="qingyi", seed=0):
    """一段弓弦乐句。seg_notes: [(dt, f_from, f_to, dur)]"""
    bus = np.zeros((N, 2))
    for i, (dt, fa, fb, d) in enumerate(seg_notes):
        rel = 0.20 if instrument == "qingyi" else 0.16
        kmax = 20 if instrument == "qingyi" else 24
        y, n = bowed_note(d, fa, fb, kmax=kmax, release=rel, seed=seed + i)
        if instrument == "qingyi":
            y = highpass(y, 180, 2)
            y = peakeq(y, 1350, 6.0, 1.6)
            y = peakeq(y, 2900, 5.0, 2.2)
            y = peakeq(y, 3000, -4.0, 1.2)
        else:                                    # jinghu: 亮、紧、鼻音, 软化刺耳段
            y = highpass(y, 400, 2)
            y = lowpass(y, 6500, 3)
            y = peakeq(y, 3200, -4.0, 1.0)
            y = peakeq(y, 1500, 3.0, 1.5)
        y = norm_peak(y)
        put(bus, t0 + dt, y, level_db, pan, tail=0.10)
    return bus

# 青衣四句（A 宫五声: A B C# E F#; 末句被 19.875s 斩停截断）
VOICE_PHRASES = [
    (0.300,  -21.0, -0.10, [(0.00, "E5", "C5s", 0.55), (0.55, "C5s", "B4", 0.45), (1.00, "B4", "A4", 0.95)]),
    (9.542,  -14.0, +0.15, [(0.00, "A4", "C5s", 0.50), (0.50, "C5s", "E5", 0.45), (0.95, "E5", "F5s", 0.40),
                            (1.35, "F5s", "E5", 0.35), (1.70, "E5", "C5s", 0.458)]),
    (13.675, -14.5, -0.10, [(0.00, "C5s", "E5", 0.40), (0.40, "E5", "F5s", 0.45), (0.85, "F5s", "F5s", 0.50),
                            (1.35, "F5s", "A5", 0.43)]),
    (15.992, -17.0, +0.10, [(0.00, "A4", "B4", 0.60), (0.60, "B4", "C5s", 0.50), (1.10, "C5s", "E5", 0.70),
                            (1.80, "E5", "F5s", 0.90), (2.70, "F5s", "F5s", 1.20), (3.90, "F5s", "E5", 0.43)]),
]
JINGHU_PHRASE = (6.264, -20.0, -0.12, [
    (0.00, "E5", "E5", 0.12), (0.12, "F5s", "F5s", 0.12), (0.24, "A5", "A5", 0.24),
    (0.48, "F5s", "F5s", 0.12), (0.60, "E5", "E5", 0.12), (0.72, "C5s", "C5s", 0.24),
    (0.96, "B4", "B4", 0.12), (1.08, "C5s", "C5s", 0.24), (1.32, "E5", "E5", 0.36),
    (1.68, "F5s", "F5s", 0.48), (2.16, "A5", "A5", 0.60), (2.76, "F5s", "E5", 0.39)])

def sub_drone():
    """Sub 低音: E1→A1→B1 30ms 连续相位滑音 + 八分余弦涌动(6dB, 拍10 起, 2s 渐入)"""
    f = np.full(N, E1)
    for t0, semi in ((11.625, 5.0), (15.750, 7.0)):
        i0 = int(round(t0 * RATE)); i1 = i0 + int(0.030 * RATE)
        f[i0:i1] *= 2 ** (np.linspace(0, semi, i1 - i0) / 12)
        if i1 < N:
            f[i1:] *= 2 ** (semi / 12)
    ph = 2 * np.pi * np.cumsum(f) / RATE
    y = (np.sin(ph) + amp(-20) * np.sin(2 * ph + 1.1))[:, None]
    env = env_curve([(0, -90), (1.5, -90), (2.4, -41), (6.6, -31), (13.2, -22), (19.8, -15), (19.875, -90)])
    t0 = beat(10)
    phase = np.clip((T - t0) / (QUARTER / 2), 0, None)
    depth = np.clip((T - t0) / 2.0, 0, 1)
    pulse = 1.0 + depth * 1.0 * (0.5 - 0.5 * np.cos(2 * np.pi * phase))   # 峰值 ×2 = +6dB
    y = y * pulse[:, None] * env
    return np.stack([y[:, 0], y[:, 0]], axis=1)

def luogu_intro(seed=100):
    """锣鼓引子: ghost 八分自 2.2s 渐强, 5.388s 收"""
    bus = np.zeros((N, 2))
    envn = [(2.20, -60), (2.28, -21), (3.3, -17), (4.4, -13), (5.2, -11)]
    k = 8
    while True:
        t = beat(k / 2) - 0.02
        if t > beat(10) - 0.03:
            break
        lvl_db = float(np.interp(t, [p[0] for p in envn], [p[1] for p in envn]))
        strong = (k % 2 == 0)
        y = small_tanggu(strong=strong, seed=seed + k)
        put(bus, q24(t), y, lvl_db, 0.0 if strong else 0.08, tail=0.12)
        if strong and k >= 12:
            tg = opera_gong("tai", seed=seed + 500 + k)
            put(bus, q24(t), tg[: int(0.12 * RATE)], lvl_db - 6.0, -0.10, tail=0.12)
        k += 1
    return bus

def luogu_bed(seed=200):
    """京剧锣鼓床: 5.4s 起八分律动, 9.5s 起十六分填充, 15.75s 加速段, 17.683s 收"""
    bus = np.zeros((N, 2))
    envn = [(4.613, -90), (5.05, -90), (5.4, -8), (9.5, -5), (15.75, -3), (17.683, -90)]
    def lvl(t):
        return float(np.interp(t, [p[0] for p in envn], [p[1] for p in envn]))
    # 阶段一: 八分 (拍 10 → 30)
    for k in range(20, 60):
        b = k / 2
        t = beat(b)
        if t >= 15.74:
            break
        strong = (k % 2 == 0)
        y = small_tanggu(strong=strong, seed=seed + k)
        put(bus, q24(t), y, lvl(t) - (2.0 if strong else 6.0), 0.05 if strong else -0.05, tail=0.10)
    # 十六分填充 (拍 19.75 → 30, e/a 位)
    for b in np.arange(19.75, 30.0, 0.25):
        if abs(b - round(b)) < 1e-6 or abs(b * 2 - round(b * 2)) < 1e-6:
            continue
        t = beat(float(b))
        if t >= 15.70:
            continue
        y = sixteenth_tap(seed=seed + int(b * 4))
        put(bus, q24(t), y, lvl(t) - 8.0, 0.12, tail=0.12)
    # 偶拍小锣点缀
    for m in range(12, 30, 2):
        t = beat(m)
        if t >= 15.7:
            break
        tg = opera_gong("tai", seed=seed + 700 + m)
        put(bus, q24(t), tg[: int(0.15 * RATE)], lvl(t) - 6.0, 0.18 if m % 4 else -0.18, tail=0.12)
    # 阶段二: 15.75–17.683 加速十六分
    env2 = [(15.75, -7.0), (17.4, -5.0), (17.683, -90)]
    for b in np.arange(30.0, 34.0, 0.25):
        t = beat(float(b))
        l2 = float(np.interp(t, [p[0] for p in env2], [p[1] for p in env2]))
        if l2 <= -80:
            continue
        y = small_tanggu(strong=(abs(b - round(b)) < 1e-6), seed=seed + 900 + int(b * 4))
        put(bus, q24(t), y, l2, 0.08, tail=0.10)
    return bus

def lead_roll(seed=300):
    """领奏滚奏 19.055–19.875: 梆鼓密度渐增, -60@19.3 → -12@19.45 → -5@19.87"""
    bus = np.zeros((N, 2))
    t = 19.055
    dt = 0.042
    i = 0
    while t < 19.86:
        lvl = float(np.interp(t, [19.30, 19.45, 19.87], [-60.0, -12.0, -5.0]))
        if lvl > -58:
            y = ban_gu_click(seed + i)
            put(bus, t, y, lvl, 0.06 * np.sin(i * 1.7), tail=0.10)
        dt *= 0.94
        t += max(dt, 0.007)
        i += 1
    return bus
# ---------------------------------------------------------------- 拟音层（v1 精选六处）
def foley_kiln(seed=41):
    """镜4 窑火: 噼啪爆点(泊松) + 膛内低鸣, 4.40–6.30s"""
    rng = np.random.default_rng(seed)
    bus = np.zeros((N, 2))
    w = window(4.40, 6.30, edge=0.15)
    rumble = lowpass(rng.normal(size=N), 90, 2)
    rumble = np.cumsum(rumble) / RATE * 30.0
    rumble = norm_peak(rumble) * w * 0.35
    bus += rumble[:, None]
    n_crack = 34
    for j in range(n_crack):
        t0 = 4.42 + rng.uniform(0, 1.82)
        ln = int(rng.uniform(0.004, 0.013) * RATE)
        i0 = int(t0 * RATE)
        cl = rng.normal(size=ln)
        cl = bandpass(cl, rng.uniform(380, 700), rng.uniform(1800, 2600)) * np.exp(-np.arange(ln) / (0.0016 * RATE))
        g = rng.uniform(0.25, 1.0) * w[i0]
        bus[i0: i0 + ln] += g * cl[:, None]
    return bus

def foley_gong_warm(seed=42):
    """镜14 铜锣共鸣: 低模态腔体尾(无击瞬态), 10.575–11.9s"""
    rng = np.random.default_rng(seed)
    n = int(1.4 * RATE)
    t = np.arange(n) / RATE
    y = np.zeros(n)
    for f0, tau, a in ((148, 0.9, 1.0), (224, 0.7, 0.6), (336, 0.5, 0.35), (96, 1.1, 0.5)):
        wob = 1 + 0.012 * np.sin(2 * np.pi * 7.3 * t + f0)
        ph = 2 * np.pi * np.cumsum(f0 * wob) / RATE
        y += a * np.sin(ph) * np.exp(-t / tau)
    w = window(10.575, 11.90, edge=0.05)[:n]
    return norm_peak(y * w)

def foley_go_stone(seed=43):
    """镜15 木棋盘落子「嗒」: 石木点击 + 枰面模态 + 微二跳, 11.292s"""
    rng = np.random.default_rng(seed)
    n = int(0.30 * RATE)
    out = np.zeros(n)
    cl = rng.normal(size=int(0.008 * RATE))
    cl = bandpass(cl, 1800, 4500) * np.exp(-np.arange(cl.size) / (0.0012 * RATE))
    out[: cl.size] += cl
    t = np.arange(n) / RATE
    for f0, tau, a in ((322, 0.10, 0.5), (512, 0.07, 0.3), (205, 0.12, 0.25)):
        ph = 2 * np.pi * f0 * t
        out += a * np.sin(ph) * np.exp(-t / tau)
    b = int(0.055 * RATE)                       # 二跳
    cl2 = rng.normal(size=int(0.006 * RATE))
    cl2 = bandpass(cl2, 1600, 3800) * np.exp(-np.arange(cl2.size) / (0.001 * RATE))
    out[b: b + cl2.size] += 0.35 * cl2
    out = norm_peak(np.tanh(1.2 * out))
    return out

def foley_skin(seed=44):
    """镜23 堂鼓皮震: 槌风 whoosh + 皮面余震 + 腔体闷响, 15.69–15.90s"""
    rng = np.random.default_rng(seed)
    n = int(0.28 * RATE)
    out = np.zeros(n)
    t = np.arange(n) / RATE
    wh = rng.normal(size=int(0.06 * RATE))
    wh = bandpass(wh, 300, 1200)
    sw = np.sin(np.pi * np.arange(wh.size) / wh.size) ** 2
    wh = wh * sw * 0.5
    out[: wh.size] += wh                        # 15.69–15.75 挥槌
    buzz = rng.normal(size=n)
    buzz = bandpass(buzz, 380, 900) * np.exp(-t / 0.09) * (t > 0.005)
    thud = lowpass(rng.normal(size=n), 150, 2) * np.exp(-t / 0.06)
    out += 0.4 * buzz + 0.55 * thud
    return norm_peak(out)

def foley_sparks(seed=45):
    """镜26 打铁花: 起始大爆 + 密集微爆雨衰减, 17.20–18.30s"""
    rng = np.random.default_rng(seed)
    bus = np.zeros((N, 2))
    w = window(17.20, 18.30, edge=0.02)
    big = rng.normal(size=int(0.03 * RATE))
    big = bandpass(big, 1500, 8000) * np.exp(-np.arange(big.size) / (0.008 * RATE))
    i0 = int(17.20 * RATE)
    bus[i0: i0 + big.size] += 1.0 * big[:, None]
    t_pts = 17.205
    dens = 150.0
    while t_pts < 18.28:
        if rng.uniform() < dens / 150.0:
            ln = int(rng.uniform(0.002, 0.008) * RATE)
            ii = int(t_pts * RATE)
            cl = rng.normal(size=ln)
            cl = highpass(cl, 3500, 2) * np.exp(-np.arange(ln) / (0.001 * RATE))
            g = rng.uniform(0.1, 0.5) * w[ii]
            bus[ii: ii + ln] += g * cl[:, None]
        t_pts += rng.exponential(1.0 / dens)
        dens *= 0.9955
    return bus

def foley_breeze(seed=46):
    """镜36 梯田微风: 柔和宽风 + 极轻气鸣, 20.0–23.8s（挂在 hit 总线, 存活于斩停之后）"""
    rng = np.random.default_rng(seed)
    n = int(4.0 * RATE)
    t = np.arange(n) / RATE
    y = bandpass(rng.normal(size=n), 300, 900)
    y *= 1.0 + 0.5 * np.sin(2 * np.pi * 0.15 * t + 0.4)
    air = 0.16 * np.sin(2 * np.pi * 990.0 * t) * (1.0 + 0.6 * np.sin(2 * np.pi * 0.11 * t))
    w = window(20.0, 23.8, edge=0.6)[:n]
    return norm_peak((y * 0.9 + air * 0.25) * w)

def pipa_bed(seed=400):
    """琵琶轮指床 9.542–11.75: 十六分 KS 轮指, HP150 + EQ2500 -3"""
    bus = np.zeros((N, 2))
    envn = [(9.4, -60), (9.9, -16), (11.3, -16), (11.75, -60)]
    step = QUARTER / 4
    pitches = ("F4s", "A4", "C5s", "E5", "A4", "F4s")
    t = 9.542
    i = 0
    while t < 11.72:
        lvl = float(np.interp(t, [p[0] for p in envn], [p[1] for p in envn]))
        if lvl > -55:
            y = pipa_pluck(PENTA[pitches[i % 6]], 0.42, seed + i)
            y = highpass(y, 150, 2)
            y = peakeq(y, 2500, -3.0, 1.0)
            put(bus, t, y, lvl, 0.10, tail=0.12)
        t += step
        i += 1
    return bus

# ---------------------------------------------------------------- 事件装配
BED_SET = {"guqin", "qingyi voice", "drone E1", "drone A1/B1", "drone eighth pulse",
           "drone pitch step", "luogu intro pulse", "luogu percussion bed", "sheng bed",
           "jinghu", "pipa bed", "luogu lead roll", "breath duck", "carve 680Hz", "title stop"}

SHENG_ENV = [(4.4, -90), (5.4, -32), (9.5, -21), (11.6, -19), (12.9, -13),
             (13.6, -17), (15.7, -15), (19.2, -12), (19.86, -11), (19.875, -90)]

def build(events_path, verbose=True):
    ev = json.load(open(str(events_path), encoding="utf-8"))
    design = ev["design"]
    buses = {k: np.zeros((N, 2)) for k in
             ("bells", "qin", "drone", "sheng", "perc", "drum", "voice", "pipa", "foley")}
    hit = np.zeros((N, 2))
    counters = {"drone": 0, "perc_bed": 0, "events": 0}
    for e in design:
        inst = e["instrument"]
        t = float(e["t"])
        sd = int(e.get("frame", 0)) * 3 + 7
        if inst in BED_SET:
            if inst == "guqin" and counters.get("guqin", 0) == 0:
                put(buses["qin"], 0.250, qin_note(1.6, sd), -25.0, -0.05, tail=0.15)
                counters["guqin"] = 1
            elif inst == "qingyi voice":
                t0, lvl, pan, notes = VOICE_PHRASES[counters.get("qingyi", 0)]
                seg = [(dt, PENTA[a], PENTA[b], d) for dt, a, b, d in notes]
                buses["voice"] += bowed_phrase(t0, seg, lvl, pan, "qingyi", sd)
                counters["qingyi"] = counters.get("qingyi", 0) + 1
            elif inst == "jinghu" and counters.get("jinghu", 0) == 0:
                t0, lvl, pan, notes = JINGHU_PHRASE
                seg = [(dt, PENTA[a], PENTA[b], d) for dt, a, b, d in notes]
                buses["voice"] += bowed_phrase(t0, seg, lvl, pan, "jinghu", sd)
                counters["jinghu"] = 1
            elif inst == "pipa bed" and counters.get("pipa", 0) == 0:
                buses["pipa"] += pipa_bed(sd)
                counters["pipa"] = 1
            elif inst in ("drone E1", "drone eighth pulse", "drone A1/B1", "drone pitch step"):
                if counters["drone"] == 0:
                    buses["drone"] += sub_drone()
                    counters["drone"] = 1
            elif inst == "luogu intro pulse" and counters.get("intro", 0) == 0:
                buses["perc"] += luogu_intro(sd)
                counters["intro"] = 1
            elif inst == "luogu percussion bed":
                counters["perc_bed"] += 1
                if counters["perc_bed"] == 1:
                    buses["perc"] += luogu_bed(sd)
            elif inst == "sheng bed" and counters.get("sheng", 0) == 0:
                buses["sheng"] += sheng_bed() * env_curve(SHENG_ENV)
                counters["sheng"] = 1
            elif inst == "luogu lead roll" and counters.get("roll", 0) == 0:
                buses["perc"] += lead_roll(sd)
                counters["roll"] = 1
            continue
        # ---- 离散击点
        lvl = float(e.get("level_db", -12.0))
        pan = float(e.get("pan") or 0.0)
        semi = float(e.get("semitones") or 0.0)
        counters["events"] += 1
        tq = q24(t)
        if inst == "tanggu large":
            put(buses["drum"], tq, tanggu("large", sd), lvl, pan)
        elif inst == "tanggu deep":
            put(buses["drum"], tq, tanggu("deep", sd), lvl, pan)
        elif inst == "tanggu short":
            put(buses["drum"], tq, tanggu("short", sd), lvl, pan)
        elif inst == "bell":
            f0 = C5 * 2 ** (semi / 12.0)
            dur = max(0.5, float(e.get("end", t + 1.0)) - t)
            put(buses["bells"], tq, bianzhong(f0, dur, sd), lvl, pan)
        elif inst == "seq ringing gong2":
            put(buses["perc"], tq, opera_gong("ring", sd), lvl, pan)
        elif inst == "seq sixteenth tap":
            put(buses["drum"], tq, sixteenth_tap(sd), lvl, pan)
        elif inst == "seq small tanggu strong":
            put(buses["drum"], tq, small_tanggu(True, sd), lvl, pan)
        elif inst == "seq small tanggu weak":
            put(buses["drum"], tq, small_tanggu(False, sd), lvl, pan)
        elif inst == "seq gong+cymbal+drum":
            put(buses["perc"], tq, cangm(sd), lvl, pan)
        elif inst == "seq small gong":
            put(buses["perc"], tq, opera_gong("tai", sd)[: int(0.2 * RATE)], lvl, pan)
        elif inst == "title hit tanggu deep":
            put(hit, TITLE, tanggu("deep", sd), lvl, pan, tail=0.10)
        elif inst == "title hit tanggu large":
            put(hit, TITLE, tanggu("large", sd), lvl, pan, tail=0.10)
        elif inst == "title hit gong":
            g = opera_gong("da", sd)
            g = peakeq(g, 240, -5.0, 0.8)
            put(hit, TITLE, g, lvl, pan, tail=0.10)
        elif inst == "title hit guqin E2":
            put(hit, TITLE, qin_note(4.0, sd), lvl, -0.03, tail=0.12)
    # ---- 拟音总线（全部在斩停前）+ 微风（斩停后 → hit 总线）
    buses["foley"] += foley_kiln() * amp(-30.0)
    put(buses["foley"], 10.575, foley_gong_warm(), -28.0, 0.0)
    put(buses["foley"], 11.292, foley_go_stone(), -24.0, 0.0)
    put(buses["foley"], 15.690, foley_skin(), -26.0, 0.0)
    buses["foley"] += foley_sparks() * amp(-22.0)
    put(hit, 20.0, foley_breeze(), -34.0, 0.0, tail=0.10)
    if verbose:
        print(f"events rendered: {counters['events']}, phrases: qingyi={counters.get('qingyi',0)} "
              f"jinghu={counters.get('jinghu',0)}")
    return buses, hit, counters
# ---------------------------------------------------------------- 后级链
ROOM_SENDS = {
    "bells": (1.1, 0.30, 11), "qin": (1.5, 0.35, 12), "sheng": (1.3, 0.22, 13),
    "perc": (0.7, 0.13, 14), "drum": (0.6, 0.15, 15), "voice": (1.4, 0.30, 16),
    "pipa": (0.9, 0.25, 17), "foley": (0.5, 0.12, 18),
}

def post_mix(buses, hit, with_foley=True):
    buses = {k: v.copy() for k, v in buses.items()}
    if not with_foley:
        buses["foley"][:] = 0
    # ① 呼吸闪避 15.42–15.745(-20dB, 45ms 余弦边沿, voice 例外)
    duck = 1.0 - window(15.42, 15.745, edge=0.045)[:, None] * (1.0 - amp(-20.0))
    for k in buses:
        if k != "voice":
            buses[k] *= duck
    # ② 680Hz 挖槽 15.95–19.875(-4dB Q1.1, 30ms 边沿)
    cw = window(15.95, 19.875, edge=0.03)[:, None]
    for k in ("perc", "sheng", "drum"):
        x = buses[k]
        buses[k] = x + cw * (peakeq(x, 680, -4.0, 1.1) - x)
    # ③ 房间混响（由处理后的总线生成）
    rooms = np.zeros((N, 2))
    for k, (d, s, sd) in ROOM_SENDS.items():
        rooms += stereo_room(buses[k], d, s, sd)
    pre = np.zeros((N, 2))
    for v in buses.values():
        pre += v
    pre += rooms
    # ④ 片名斩停: 19.875s 起 24ms 平滑增益 → 0（hit 总线不受影响）
    i0 = int(round(TITLE * RATE))
    i1 = i0 + int(0.024 * RATE)
    fade = np.ones(N)
    fade[i0:i1] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, i1 - i0))
    fade[i1:] = 0.0
    pre *= fade[:, None]
    # ⑤ hit 总线 + 暗房间
    hit_room = lowpass(stereo_room(hit, 0.66, 0.37, 19), 3000, 2)
    final = pre + hit + hit_room
    # ⑥ 片尾 0.25s 线性收尾
    fk = int(0.25 * RATE)
    final[-fk:] *= np.linspace(1.0, 0.0, fk)[:, None]
    return final

# ---------------------------------------------------------------- 响度规范与输出
def measure_pipe(x):
    raw = np.ascontiguousarray(x, dtype="<f4").tobytes()
    p = sp.run([FF, "-hide_banner", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
                "-af", "loudnorm=I=-14.8:TP=-1.3:print_format=json", "-f", "null", "-"],
               input=raw, stderr=sp.PIPE, check=True)
    js = json.loads(re.findall(r"\{[^{}]*\}", p.stderr.decode("utf-8", "replace"))[-1])
    return float(js["input_i"]), float(js["input_tp"])

def measure_file(path):
    p = sp.run([FF, "-hide_banner", "-i", str(path),
                "-af", "loudnorm=I=-14.8:TP=-1.3:print_format=json", "-f", "null", "-"],
               stderr=sp.PIPE, check=True)
    js = json.loads(re.findall(r"\{[^{}]*\}", p.stderr.decode("utf-8", "replace"))[-1])
    return float(js["input_i"]), float(js["input_tp"])

def render_master(x, out_path, target_i=-14.8, target_tp=-1.3):
    i_i, i_tp = measure_pipe(x)
    gain = target_i - i_i
    limit = 0.80
    hist = []
    for it in range(5):
        af = (f"volume={gain:.4f}dB,alimiter=limit={limit:.4f}:level=0,"
              f"atrim=end_sample={N}")
        sp.run([FF, "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2",
                "-i", "pipe:0", "-af", af, "-c:a", "pcm_s24le", str(out_path)],
               input=np.ascontiguousarray(x, dtype="<f4").tobytes(), check=True)
        i2, tp2 = measure_file(out_path)
        err_i = target_i - i2
        err_tp = target_tp - tp2
        hist.append((it, round(gain, 2), round(limit, 3), round(i2, 2), round(tp2, 2)))
        if abs(err_i) <= 0.25 and tp2 <= target_tp + 0.02:
            break
        gain += err_i
        if tp2 > target_tp:
            over = tp2 - target_tp
            limit = max(0.35, limit * 10 ** (-(over + 0.1) / 40.0))
    return hist

def extract_orig(orig_mp4, out_path):
    sp.run([FF, "-loglevel", "error", "-y", "-i", str(orig_mp4), "-vn",
            "-af", "atrim=end_sample=1152000", "-c:a", "pcm_s16le",
            "-ar", "48000", "-ac", "2", str(out_path)], check=True)

def main():
    ap = argparse.ArgumentParser(description="《China》Muse 版 24s 配乐+拟音母带合成")
    ap.add_argument("--events", default=str(DEFAULT_EVENTS))
    ap.add_argument("--orig", default=str(DEFAULT_ORIG))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--work-dir", default=str(DEFAULT_WORK))
    ap.add_argument("--skip-orig", action="store_true")
    args = ap.parse_args()
    out_dir = Path(args.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    work_dir = Path(args.work_dir); work_dir.mkdir(parents=True, exist_ok=True)

    print("[1/5] 合成事件与总线 ...")
    buses, hit, counters = build(args.events)
    print("[2/5] 完整版后级链 ...")
    full = post_mix(buses, hit, with_foley=True)
    print("[3/5] 纯音乐版后级链 ...")
    music = post_mix(buses, hit, with_foley=False)
    print("[4/5] loudnorm/alimiter 渲染 ...")
    h1 = render_master(full, out_dir / "china_muse_score_v1.wav")
    h2 = render_master(music, out_dir / "china_muse_music_v1.wav")
    sp.run([FF, "-loglevel", "error", "-y", "-i", str(out_dir / "china_muse_score_v1.wav"),
            "-c:a", "pcm_s16le", str(out_dir / "china_muse_score_v1_16bit.wav")], check=True)
    if not args.skip_orig:
        print("[5/5] 抽取原片参考音轨 ...")
        extract_orig(args.orig, out_dir / "china_orig_audio.wav")
    cues = dict(plan="muse-v1", rate=RATE, duration=DUR, title_frame=TITLE_F,
                counters={k: v for k, v in counters.items()},
                full_history=h1, music_history=h2)
    (work_dir / "muse-score-cues.json").write_text(
        json.dumps(cues, ensure_ascii=False, indent=1), encoding="utf-8")
    print("完成。输出目录:", out_dir)
    for it, g, lim, i2, tp2 in h1:
        print(f"  full  iter{it}: gain={g:+.2f}dB limit={lim:.3f} -> LUFS={i2:.2f} TP={tp2:.2f}")
    for it, g, lim, i2, tp2 in h2:
        print(f"  music iter{it}: gain={g:+.2f}dB limit={lim:.3f} -> LUFS={i2:.2f} TP={tp2:.2f}")

if __name__ == "__main__":
    main()
