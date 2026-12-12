# 《China》

**全网百万人看过的爆款中国宣传片是如何制作的？**

简体中文 | [English](README.en.md)

https://github.com/user-attachments/assets/fd29a0ce-001c-4222-89ee-8253418c479a

上面播放的是 720p 压缩版（9.4 MB）。截至 2026 年 12 月 5 日，原片播放 97.7 万次，幕后制作视频 40 万次。[下载 1080p 原片](https://github.com/zahT3/china/releases/latest)（V9.14，119 MB，就是发在抖音和 X 上的那一版）。

一支 24 秒的短片。36 个镜头里各有一道弧，弧顶都落在画高 50.5% 的同一条线上，镜头之间全是硬切。作者 zahT3 指导 Claude Code，在 2026 年 11 月 27 日到 12 月 2 日之间做了 V5 到 V9.15。这个仓库收录它的代码、提示词、工作记录和教程，以及从中整理出来的工作流。

[![《China》的 36 个镜头，每个镜头取中间一帧](docs/contact-sheet.jpg)](https://github.com/zahT3/china/releases/latest)

## 从哪看起

- [通用工作流.md](通用工作流.md)：用 coding agent 做短片的十步。每一步写明《China》在这里绕的弯和代价，末尾有可以直接抄进自己 AGENTS.md 的规矩。英文版：[general-workflow.md](general-workflow.md)。
- [工作流.md](工作流.md)：这支片子实际是怎么做出来的：每一步谁做、谁拍板，每天改了几版。
- [教程.md](教程.md)：具体做法：量参考片、生成底图、锁弧、修视频卡顿、代码做的镜头、Blender 和配乐。
- [AGENTS.md](AGENTS.md)：让 agent 复刻这支片子的说明。

## 怎么做的

- 作者只做判断：说清想要什么、给候选打分、看片、批准每一笔花费、听配乐、定稿。其余都由 Claude Code 完成：量参考片、写提示词和代码、调用生成模型、渲染、合成、记录。
- 画面：36 个镜头里，14 个是 Seedance 生成的视频，11 个是静帧（Seedream、GPT Image），10 个是代码做的动画，1 个是 Blender 渲染。
- 锁弧：`lock.py` 先量出每张底图里那道弧，渲染器再按它取景，让弧顶落在 50.5%。
- 配乐：Lyria 生成单件乐器的独奏和单击，`audio/score_v11.py` 按拍子编排。
- 生成费用：画面约 ¥210（推算），Lyria $2.24。

## 复刻

用 Claude Code 或 Codex 打开这个仓库，说"按 AGENTS.md 复刻"。agent 每次花钱前会先报价，在需要人看、人听的地方停下来等你。

- 原片的生成素材（底图、视频片段、乐器素材）没有收录，重新生成的画面和音乐会和原片不同。缺什么、为什么，见 [EXCLUDED.md](EXCLUDED.md)。
- 脚本出的是 V9.15。它比发布版多修了两段卡顿（字盘 7.0–7.4 秒、天眼 11.6–12.6 秒），看不出区别，音轨相同。
- 需要：Python 3.11 和 [requirements.txt](requirements.txt) 里的包；ffmpeg；Blender 5.1.2；火山方舟（Seedream、Seedance）和 OpenRouter（Lyria）的 key；一个调用 GPT Image 的出图命令。字幕用 macOS 的 Times 字体。
- 生成费用约 ¥100.6，加 $0.32，不含 GPT Image（推算，明细见 AGENTS.md）。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `AGENTS.md` | 给 agent 的复刻说明 |
| `通用工作流.md`、`general-workflow.md` | 用 coding agent 做短片的十步，中文和英文 |
| `工作流.md` | 这支片子实际的流程 |
| `教程.md` | 做法，以及每个数字的出处 |
| `EXCLUDED.md` | 没收录什么，复刻时缺什么 |
| `docs/` | 讲解图和它们的源文件，成片缩略图 |
| `china-v4/lettering.py` | 字幕字形，Codex 为 V4 写的 |
| `china-v5-claude/` | 原工程的代码和提示词，目录结构不变 |
| `china-v5-claude/README.md` | 工作记录，每版一行 |
| `china-v5-claude/cut*.py` | 剪辑表，每版一个，共 14 个 |
| `china-v5-claude/render.py`、`v*.py`、`lock.py` | 渲染器和锁弧 |
| `china-v5-claude/gen/` | 调用 Seedream、Seedance，重排帧，修片 |
| `china-v5-claude/analysis/` | 测量弧、剪点和卡顿 |
| `china-v5-claude/audio/` | 配乐：Lyria 提示词、取音、编排 |
| `china-v5-claude/blender/` | Blender 场景脚本 |
| `china-v5-claude/plates/`、`plates7/` | GPT Image 底图的提示词 |

## 借来的东西

剪法、There’s / more to / discover 三个词和"弧线就是地平线"的做法，来自 Anthropic 的 [Claude Opus 5.5 发布片](https://x.com/claudeai/status/2102435511222890900)；开头山脊上的小人参考了 [Fable 5.2 发布片](https://x.com/claudeai/status/2119867114450268322)。两支片子的画面和声音都没有用到。本项目和 Anthropic 没有关系。千里江山图是公版。

## 署名

《China》© 2026 zahT3。V5–V9.15 由 zahT3 指导 Claude Code 制作；字幕字形 `china-v4/lettering.py` 由 Codex 为 V4 编写。引用格式见 [CITATION.cff](CITATION.cff)，GitHub 页面上的"Cite this repository"会显示它。

## 许可证

- 代码（`.py`、`.sh`）：[MIT](LICENSE)。
- 成片，以及取自成片的缩略图 `docs/contact-sheet.jpg`：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。署名后可以转载、改编，不能商用。
- 其余文件，包括提示词、文档和讲解图：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
- 上面"借来的东西"属于原作者，不在这几份许可证里。
