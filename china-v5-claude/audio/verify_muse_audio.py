# -*- coding: utf-8 -*-
"""《China》Muse 版音轨客观验收 + 原片对比图

python verify_muse_audio.py
  实测三个 WAV: 时长 / integrated LUFS / true peak dBTP / 分段 RMS / 477帧落点 / 帧包络相关性(与原片)
  输出 study/muse-audio-verify.json 与 study/muse-audio-compare.png
"""
from __future__ import annotations
import json
import subprocess as sp
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["font.family"] = ["Microsoft YaHei", "SimHei", "sans-serif"]
matplotlib.rcParams["axes.unicode_minus"] = False

RATE = 48000
FPS = 24
N_REF = RATE * 24
TITLE_F = 477

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
WORK = _REPO_ROOT / "china-v5-claude"
OUT_DIR = Path(__file__).resolve().parent / "out"
STUDY = WORK / "study"
EVENTS = _REPO_ROOT / "docs" / "data" / "orig-audio-events.json"
REF = STUDY / "orig-audio.wav"
FF = "ffmpeg"

SEGMENTS = [(0.0, 2.3), (2.3, 11.6), (11.6, 15.75), (15.75, 19.875), (19.875, 24.0)]
BANDS = {"low": (None, 150), "mid": (150, 2000), "high": (2000, None)}


def loudnorm_of(path):
    p = sp.run([FF, "-hide_banner", "-i", str(path),
                "-af", "loudnorm=I=-14.8:TP=-1.3:print_format=json", "-f", "null", "-"],
               stderr=sp.PIPE, check=True)
    js = json.loads(re.findall(r"\{[^{}]*\}", p.stderr.decode("utf-8", "replace"))[-1])
    return dict(lufs=float(js["input_i"]), tp=float(js["input_tp"]),
                lra=float(js["input_lra"]), thresh=float(js["input_thresh"]))


def load_mono_stereo(path):
    x, sr = sf.read(str(path), always_2d=True)
    assert sr == RATE, f"{path}: sample rate {sr}"
    return x.astype(np.float64)


def rms_db(x):
    return 10 * np.log10(np.mean(x ** 2) + 1e-24)


def frame_rms(x):
    n = len(x) // 2000 * 2000
    b = x[:n].reshape(-1, 2000, x.shape[1])
    return 10 * np.log10(np.mean(b ** 2, axis=(1, 2)) + 1e-24)


def band_frame_rms(x, lo, hi):
    sos = []
    if lo:
        sos.append(signal.butter(3, lo, "high", fs=RATE, output="sos"))
    if hi:
        sos.append(signal.butter(3, hi, "low", fs=RATE, output="sos"))
    y = x
    for s in sos:
        y = signal.sosfilt(s, y, axis=0)
    return frame_rms(y)


def analyze(path, ref_frame_rms, ref_band, cut_frames):
    x = load_mono_stereo(path)
    info = sf.info(str(path))
    dur = len(x) / RATE
    ln = loudnorm_of(path)
    segs = {f"{a:.3f}-{b:.3f}s": round(rms_db(x[int(a * RATE):int(b * RATE)]), 2)
            for a, b in SEGMENTS}
    fr = frame_rms(x)
    i0 = TITLE_F
    peak_title = float(np.max(np.abs(x[i0 * 2000:(i0 + 1) * 2000])))
    bands = {k: band_frame_rms(x, lo, hi) for k, (lo, hi) in BANDS.items()}
    n = min(len(fr), len(ref_frame_rms))
    corr = float(np.corrcoef(fr[:n], ref_frame_rms[:n])[0, 1])
    corr_b = {k: float(np.corrcoef(bands[k][:n], ref_band[k][:n])[0, 1]) for k in bands}
    return dict(file=str(path), samplerate=info.samplerate, channels=info.channels,
                subtype=info.subtype, duration_s=round(dur, 6),
                duration_ok=bool(abs(dur - 24.0) <= 0.005),
                lufs=round(ln["lufs"], 2), tp_dbtp=round(ln["tp"], 2), lra=round(ln["lra"], 2),
                segment_rms_dbfs=segs,
                title_frame_peak_dbfs=round(20 * np.log10(peak_title + 1e-24), 2),
                frame_rms=fr.tolist(),
                band_frame_rms={k: v.tolist() for k, v in bands.items()},
                env_corr_total=round(corr, 4), env_corr_bands={k: round(v, 4) for k, v in corr_b.items()})


def waveform_env(x, block=512):
    n = len(x) // block * block
    b = np.abs(x[:n, 0]).reshape(-1, block)
    return b.max(axis=1), -b.min(axis=1) if False else None


def main():
    ev = json.load(open(str(EVENTS), encoding="utf-8"))
    cut_frames = [s["start"] for s in ev["shots"]]
    ref = load_mono_stereo(REF)
    ref_fr = frame_rms(ref)
    ref_bands = {k: band_frame_rms(ref, lo, hi) for k, (lo, hi) in BANDS.items()}

    results = {}
    for key, name in (("full", "china_muse_score_v1.wav"),
                      ("music", "china_muse_music_v1.wav"),
                      ("orig", "china_orig_audio.wav")):
        print("分析", name, "...")
        results[key] = analyze(OUT_DIR / name, ref_fr, ref_bands, cut_frames)

    # 参考轨自身指标
    ref_ln = loudnorm_of(REF)
    results["reference"] = dict(file=str(REF), lufs=round(ref_ln["lufs"], 2),
                                tp_dbtp=round(ref_ln["tp"], 2))

    out_json = STUDY / "muse-audio-verify.json"
    out_json.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------- 对比图: 2 列(原片/合成) × 3 行(波形/帧RMS/三频段)
    tt_f = np.arange(len(ref_fr)) / FPS
    fig, axes = plt.subplots(3, 2, figsize=(16, 10), sharex="col")
    fig.suptitle("《China》原片 vs Muse 合成版 · 声学对比（24.000s / 48kHz）", fontsize=14)

    wf_ref, _ = waveform_env(ref)
    wf_our, _ = waveform_env(load_mono_stereo(OUT_DIR / "china_muse_score_v1.wav"))
    tb = np.arange(len(wf_ref)) * 512 / RATE
    tbo = np.arange(len(wf_our)) * 512 / RATE

    for col, (data, label, color) in enumerate((
            (results["orig"], "原片 China-V9.14 (CC BY-NC 4.0)", "#4a6fa5"),
            (results["full"], "Muse 合成版 china_muse_score_v1", "#b0532a"))):
        fr = np.array(data["frame_rms"])
        tb2 = np.arange(len(fr)) / FPS
        # 行0 波形
        ax = axes[0, col]
        if col == 0:
            ax.fill_between(tb, -wf_ref, wf_ref, color=color, linewidth=0)
        else:
            ax.fill_between(tbo, -wf_our, wf_our, color=color, linewidth=0)
        ax.set_ylim(-1.05, 1.05); ax.set_ylabel("波形")
        ax.set_title(label, fontsize=11)
        # 行1 帧 RMS
        ax = axes[1, col]
        ax.plot(tb2, fr, color=color, lw=1.2)
        ax.set_ylabel("帧 RMS (dBFS)")
        # 行2 三频段
        ax = axes[2, col]
        for bk, (bc, blab) in zip(("low", "mid", "high"),
                                  (("#7a5230", "低 <150Hz"), ("#3f7d4e", "中 150–2k"), ("#2a5d8f", "高 >2k"))):
            bv = np.array(data["band_frame_rms"][bk])
            ax.plot(np.arange(len(bv)) / FPS, bv, color=bc, lw=1.0, label=blab)
        ax.set_ylabel("频段帧能量 (dBFS)")
        ax.set_xlabel("时间 (s)")
        ax.legend(loc="lower right", fontsize=8)

    for ax in axes.ravel():
        for cf in cut_frames:
            ax.axvline(cf / FPS, color="0.75", lw=0.6, zorder=0)
        ax.axvline(TITLE_F / FPS, color="crimson", lw=1.4, ls="--", zorder=1)
        ax.set_xlim(0, 24)
    axes[2, 0].annotate("片名斩停 19.875s", xy=(19.875, axes[2, 0].get_ylim()[1] * 0.92),
                        color="crimson", fontsize=9, ha="right")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    out_png = STUDY / "muse-audio-compare.png"
    fig.savefig(out_png, dpi=110)
    print("对比图:", out_png)

    # ------- 控制台报告
    print("=" * 88)
    hdr = f"{'文件':44s} {'时长':>8s} {'LUFS':>7s} {'TP':>6s} {'相关':>6s} {'低':>6s} {'中':>6s} {'高':>6s}"
    print(hdr)
    for key in ("full", "music", "orig"):
        r = results[key]
        print(f"{Path(r['file']).name:44s} {r['duration_s']:8.4f} {r['lufs']:7.2f} {r['tp_dbtp']:6.2f} "
              f"{r['env_corr_total']:6.3f} {r['env_corr_bands']['low']:6.3f} "
              f"{r['env_corr_bands']['mid']:6.3f} {r['env_corr_bands']['high']:6.3f}")
    print("-" * 88)
    r = results["full"]
    print("完整版分段 RMS:", r["segment_rms_dbfs"])
    print("完整版 477 帧落点峰值 dBFS:", r["title_frame_peak_dbfs"])
    print("参考轨:", results["reference"])
    print("验收:", json.dumps(dict(
        duration_ok_full=results["full"]["duration_ok"],
        duration_ok_music=results["music"]["duration_ok"],
        duration_ok_orig=results["orig"]["duration_ok"],
        lufs_ok=bool(abs(results["full"]["lufs"] + 14.8) <= 0.5),
        tp_ok=bool(results["full"]["tp_dbtp"] <= -1.3),
        corr_ok=bool(results["full"]["env_corr_total"] >= 0.80)), ensure_ascii=False))


if __name__ == "__main__":
    main()
