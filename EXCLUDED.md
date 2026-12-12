# 没有收录的东西

这个仓库只收代码、提示词和文档，下面几类没有收录。复刻时要自己补的东西，做法写在 [AGENTS.md](AGENTS.md)。路径以 `china-v2/`、`china-v3/`、`china-v4/` 开头的在仓库根目录，其余都在 `china-v5-claude/` 下。

## 参考片

Anthropic 的 Claude Opus 5.5 和 Fable 5.2 发布片有版权。仓库里只有从中量出的数字和文字描述，没有它们的画面和声音，也没有用它们的帧拼的对照图和逐帧测量数据。要复现教程第 2 节的测量，需要自己找到这两支片子：[Opus 5.5](https://x.com/claudeai/status/2102435511222890900)、[Fable 5.2](https://x.com/claudeai/status/2119867114450268322)。

## 生成的素材和渲染输出

原工程共 6.9 GB，大部分是模型生成的，可以用仓库里的提示词重新生成，只是结果不会和原片一样。成片在 [Releases](https://github.com/zahT3/china/releases/latest)。

| 没收录的 | 大小 | 怎么重新做 |
|---|---:|---|
| `plates/`、`plates6/`、`plates7/`、`plates9/` 底图 | 575 MB | 用 `plates/prompts.json`、`plates7/prompts.json`（GPT Image）和 `gen/stills*.json`（Seedream）重新生成，再跑 `lock.py` |
| `gen/first/` 首帧 | 70 MB | 跑 `gen/firstframes.py`、`gen/first98.py`；V9.10 的天眼首帧 `gen/stills910/fastfix_a.png` 是 Seedream 改出来的 |
| `gen/video/` Seedance 片段 | 108 MB | 用 `gen/videos*.json` 重新生成，再用 `analysis/cadence.py` 量卡顿 |
| `gen/retimed/`、`gen/qianli_wash/`、`gen/qianli_wash2/`、`gen/jade9/`、`gen/stills910/`、`gen/stills911/` | 559 MB | 脚本输出或生成图，按 `README.md` 里的命令重跑 |
| `dl/` 千里江山图扫描 | 190 MB | 公版。从 Wikimedia Commons 下载 `王希孟千里江山图卷.png`（153,767×6,110），裁出第 19,230–32,700 列。同目录的 `locate.json` 原文写在 `AGENTS.md` |
| `blender/*.blend`、`dish_tex.png` 和渲染出的帧序列 | 161 MB | `.blend` 由脚本生成；`dish_tex.png` 用 `plates/prompts.json` 的 `qinghua_dish` 生成后放大一倍；帧序列重新渲染 |
| `audio/v11/gen/` 36 段 Lyria 素材 | 24 MB | 用 `audio/v11/prompt_*.txt` 和 `audio/v10/lyria_request.py` 重新生成。`score_v11.py` 里切点的秒数是按原素材写的，换了素材要用 `strokes.py`、`notes.py`、`pick.py` 重新找 |
| `audio/v10/gen/` Lyria Pro 素材，`audio/*.wav` 等配乐渲染和分析输出 | 506 MB | 重跑脚本即可 |
| `out/` 成片、对照片、无声母版 | 4.2 GB | 渲染器输出。发布版在 Releases |
| `timeline*.json` | 0.4 MB | 渲染器出片时写的镜头表，重新渲染即生成 |

## V1–V4

V1–V4 是作者和 Codex 做的，不在这个仓库里。例外是字幕字形 `china-v4/lettering.py`（Codex 写的），V5 以后的渲染器都要导入它。

下面几样 V2–V4 的文件仓库里没有，用到它们的脚本会跑不起来：

| 缺的文件 | 谁用 | 缺了会怎样 |
|---|---|---|
| `china-v2/guqin.wav`（古琴） | `audio/score_v11.py`，一加载就读 | 所有配乐方案都跑不起来 |
| `china-v3/drums.wav`（堂鼓） | `audio/score_v11.py` 的 K 方案 | 定稿配乐的 30 记堂鼓都来自它 |
| `china-v4/picture-timeline.json` | `analysis/measure.py` | 只影响和 V4 的对比测量 |
| V4 的成片和配乐 | `export.sh`、`export6.sh` | 只影响 V5b、V6 时期和 V4 的对照片 |
| `audio/score_v6.py`、`audio/score-v6.wav` | `export8.sh` 默认配的音轨 | 素材来自 V2–V4，复刻用不到 |

古琴和堂鼓怎么补，见 AGENTS.md"开工前要用户补的"第 3 条。

## 日志和账本

生成时的调用日志和花费账本没有收录。提示词都在 `plates*/prompts.json` 和 `gen/*.json` 里，花费总数写在教程里。
