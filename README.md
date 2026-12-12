# 《China》复刻 · Muse 全流程版（china-muse-）

> **在线观看成片（GitHub Pages · 支持自研国乐版 / 原片音轨版无缝 A/B 切换与 36 镜时间轴跳转）**：[https://himing234-collab.github.io/china-muse-/](https://himing234-collab.github.io/china-muse-/)

> 基于 [zahT3/china](https://github.com/zahT3/china)（MIT 许可）按 `AGENTS.md` 完整复刻与重构。  
> 剪法与 `There’s / more to / discover` 标题节奏借自 Anthropic 的 Opus 5.5 发布片（原片说明见 [docs/upstream/README.md](docs/upstream/README.md)）。

![全36镜终版成片样张](docs/images/final-contact-sheet.jpg)

## 项目特点

与原片混合使用 Seedream / GPT Image / Seedance / Blender / 2 GB 公版扫描图 / Lyria 音频不同，本版本**全视觉链路统一采用 Muse 自带图片与视频模型完成创作，并配套了完全开源自研的物理建模国乐配乐与拟音合成管线**：

- **36 镜底图（Muse Image）**：36 镜全部在统一 `50.5%` 共享弧线约束下重新出图并完成弧顶几何标定（[`china-v5-claude/lock.json`](china-v5-claude/lock.json)）。
  - 镜 5 改用蓝白蝶鱼纹扎染布方案；
  - 镜 6《千里江山图》直接由 Muse 出图（无需下载 2 GB 公版扫描）；
  - 镜 18 浑仪线稿由 Muse 单独出白描静帧；
  - 镜 22 改为大都市夜景斜拉桥灯带弧线。
- **22 镜动态视频（Muse Video）**：从锁弧取景后的首帧生成（1248×704、24fps、5.00s），覆盖原片 13 条实拍/视频镜 + 原片代码动画/Blender 青花盘的 9 条改写镜（镜 28 舞龙、镜 32 小笼包为 5 帧短镜，改静帧缓推）。
  - 全 22 条提示词基于对原片的逐帧 DIS 光流实测校准速率与事件时序（[`docs/prompts/video-prompts.md`](docs/prompts/video-prompts.md)）。
  - 单帧入点精细卡点（[`china-v5-claude/gen/video/inp.json`](china-v5-claude/gen/video/inp.json)）：例如镜 15 围棋白子无手入画在第 5 帧精准着盘、镜 23 堂鼓双槌第 2 帧狠砸鼓皮严丝合缝踩中 `15.750s` 全片最大鼓点、镜 14 铜锣避开木槌闪入。
  - 新增视频弧线锁定模块 [`china-v5-claude/stab_r1.py`](china-v5-claude/stab_r1.py) 与渲染入口 [`china-v5-claude/render_r1.py`](china-v5-claude/render_r1.py)，把镜 8 黄山云海 4.44% 的镜头上移漂移压至 `0.74%`。
- **24.000s 自研物理/模态建模国乐与拟音母带**：[`china-v5-claude/audio/build_muse_score.py`](china-v5-claude/audio/build_muse_score.py)
  - 严格对齐原片 70 个击点与 `116 → 124 → 137 BPM` 加速曲线（[`docs/data/orig-audio-events.json`](docs/data/orig-audio-events.json)）；
  - 纯 `numpy` / `scipy` 物理建模合成：堂鼓膜模态、京剧大小锣非谐金属模态、编钟 2-5-3 动机（F#5/B4/G#4）、Karplus-Strong 古琴 E2 与琵琶、笙和声床、戏曲滑音领奏、持续 Sub 低音 `E1 → A1 → B1` 八分脉动、6 处镜内拟音，以及 `15.42–15.75s` 吸气闪避与 `19.875s`（第 477 帧）24ms 斩停 + 片名大锣爆发；
  - 声学客观验收：`-14.6 LUFS` / `-1.3 dBFS`，与原片逐帧能量包络总相关性 **0.943**（低频 `0.950` / 中频 `0.934` / 高频 `0.752`）。

![自研配乐与原片声学对比](docs/images/audio-compare.png)

---

## 成片与离线资产下载（Releases）

成片母带与离线可复现素材包均已发布在 **[GitHub Releases (v1.0.0)](https://github.com/himing234-collab/china-muse-/releases/latest)**：

| 文件 | 说明 | 体积 |
|---|---|---:|
| `China-Muse-v1.0-master-muse-score.mp4` | **主成片母带**：1920×1080 / 24fps / 576 帧 / H.264 CRF 14 / 自研国乐与拟音（`-14.6 LUFS`） | 101.9 MB |
| `China-Muse-v1.0-web-muse-score.mp4` | **Web 轻量播放版**：1080p CRF 21 + faststart，便于在线快速预览 | 24.1 MB |
| `China-Muse-v1.0-master-orig-audio.mp4` | **原片音轨对照版**：同一画面 + 原片 V9.14 音轨（音轨为 CC BY-NC 4.0，署名、非商用） | 101.9 MB |
| `China-Muse-v1.0-assets.zip` | **离线复现资产包**：36 张 Muse 底图 + 24 张锁弧首帧 + 22 条单镜视频 + 自研 WAV 音频母带 | 234.7 MB |

---

## 仓库目录导览

```text
.
├── README.md                              # 本说明
├── LICENSE                                # MIT License (Copyright (c) 2026 zahT3)
├── requirements.txt                       # Python 依赖
├── china-v4/
│   └── lettering.py                       # 字幕字形（已加 Windows Times New Roman 字体回退）
├── china-v5-claude/
│   ├── cut_r1.py                          # 本版 36 镜剪辑表（22 视频 + 14 静帧，挂载 inp.json）
│   ├── stab_r1.py                         # 视频弧线锁定模块
│   ├── render_r1.py                       # 成片渲染入口（v98 管线 + 弧线锁定）
│   ├── qa_composite.py                    # 合成级弧顶稳定性测量工具
│   ├── lock.py / lock.json                # 36 镜 Muse 底图弧顶标定代码与参数
│   ├── gen/first_r1.py                    # 锁弧取景首帧生成脚本
│   ├── gen/video/inp.json                 # 22 镜单帧卡点入点表
│   ├── gen/video/stab_r1.json             # 稳弧开关白名单配置（仅镜 8 开启）
│   └── audio/
│       ├── build_muse_score.py            # 自研 24s 国乐配乐与拟音合成脚本
│       └── verify_muse_audio.py           # 响度、对齐度与原片包络对比验收脚本
└── docs/
    ├── prompts/storyboard-36.md / .json   # 36 镜完整底图 + 视频提示词清单
    ├── prompts/video-prompts.md / .json   # 22 镜校准后英文视频提示词
    ├── video-prompt-plan.md               # 视频提示词策划方案
    ├── rhythm-and-sound.md                # 全片剪辑节奏图与三层声场表
    ├── orig-motion-analysis.md            # 原片 36 镜光流与运动量实测分析
    ├── orig-audio-analysis.md             # 原片 K27 声音结构与频段实测分析
    ├── data/orig-audio-events.json        # 机器可读原片音频事件表
    ├── images/                            # 成片样张、36 镜图集、抽帧审片表、音频对比图
    └── upstream/                          # 原仓库 README 归档
```

---

## 本地一键复现

### 1. 环境准备

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# 需确保 ffmpeg / ffprobe 在 PATH 中
```

### 2. 一键重新合成自研 24 秒国乐配乐（无需任何付费 API）

```bash
cd china-v5-claude
python audio/build_muse_score.py
# 输出至 china-v5-claude/audio/out/china_muse_score_v1.wav（24.000s, 48kHz, -14.8 LUFS）
```

### 3. 一键重渲染 1080p 成片

从 [Releases](https://github.com/himing234-collab/china-muse-/releases/latest) 下载 `China-Muse-v1.0-assets.zip` 并解压到仓库根目录（文件会自动落位到 `china-v5-claude/` 对应目录），随后运行：

```bash
cd china-v5-claude
# 渲染无声 1080p 24fps 母带（576 帧）
python render_r1.py --cut cut_r1 --name r1

# 封装自研国乐配乐
ffmpeg -y -i out/r1-silent.mp4 -i audio/out/china_muse_score_v1.wav ^
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -movflags +faststart -shortest ^
  out/China-Muse-v1.0.mp4
```

---

## 视觉总览

<details>
<summary>点击展开：全 36 镜锁弧首帧图集与 22 镜视频抽帧审片表</summary>

![36镜图集1](docs/images/atlas-1.jpg)
![36镜图集2](docs/images/atlas-2.jpg)
![36镜图集3](docs/images/atlas-3.jpg)
![22镜视频抽帧审片表](docs/images/video-qa-sheet.jpg)

</details>

---

## 许可与署名

- 本仓库代码沿用原仓库 **MIT License**（`Copyright (c) 2026 zahT3`）。
- 片尾保留原作者署名 `@zahT3`；发布与二次分发请注明「基于 [zahT3/china](https://github.com/zahT3/china)」。
- Release 中的 `China-Muse-v1.0-master-orig-audio.mp4` 所含原片音轨遵循原片 **CC BY-NC 4.0**（署名、非商业用途）；`China-Muse-v1.0-master-muse-score.mp4` 与 `China-Muse-v1.0-web-muse-score.mp4` 使用的是本仓库 `build_muse_score.py` 生成的自研音轨。

