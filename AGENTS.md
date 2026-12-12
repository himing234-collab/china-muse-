# AGENTS.md：复刻《China》

这份说明写给在本仓库里工作的 AI agent（Claude Code、Codex 等）。目标是用本仓库的代码和提示词，重新做出一支和《China》V9.15 同结构的 24 秒片子：36 镜、576 帧、每镜弧顶落在画高 50.5%、同样的字幕和剪点。

原片的生成素材没有收录。重新生成的画面和音乐会和原片不同，剪辑表里按原素材调的参数要跟着重调。做法和数字的来历见 [教程.md](教程.md)，缺什么见 [EXCLUDED.md](EXCLUDED.md)。

这份说明没有花钱实跑过。里面的路径、任务名、锁弧名单和首帧配对用脚本对原工程核对过（2026-12-04）。

## 规矩

1. **花钱之前先报价，等用户明确同意。** 每一批单独问，写清模型、分辨率、张数或秒数、单价、合计。默认用逐镜清单里原片的模型和设置；更便宜的档位作为选项列出，由用户选。
2. **`gen/ark.py` 一定带任务名。** 不带名字，它会把整个 json 里的任务全跑一遍，例如 `gen/stills9.json` 有 65 个。
3. **Key 只从环境变量读。** 复刻要用 `ARK_API_KEY`（火山方舟：Seedream、Seedance）和 `OPENROUTER_API_KEY`（Lyria）。不打印，不写进文件、日志和 commit。缺哪个就停下，告诉用户变量名。
4. **只把这一步需要的东西发给第三方。** 发出去的只有提示词、Seedance 的首帧，以及两张参考图：`gen/first/umbrella_blender_ref.png` 和 `gen/first/v98_fast.png`。用户自己的其他文件不上传。
5. **下载先问。** 千里江山图扫描约 2 GB，下载前告诉用户文件名、来源和大小。参考片（Anthropic 的 Opus 5.5、Fable 5.2 发布片）复刻用不到，不要下载。
6. **Blender 场景只用 `blender/*.py` 生成**，不手改 `.blend`。
7. **原来的剪辑表不改。** 调参写进新文件 `cut_r1.py`，照 `cut_v915.py` 的写法：`SHOTS=copy.deepcopy(cut_v915.SHOTS)`，沿用 `TITLES`、`START`、`END`、`CREDIT`，抄它的 `at()` 和 `schedule()`，再改要改的镜头。原工程也是按版本另存剪辑表（`cut_v5b.py` … `cut_v915.py`，共 14 个）。
8. **每一步做完就量**，用"验收"一节的命令，不凭感觉判断。
9. **署名和出处照留。** 片尾 `CREDIT` 是原作者的 `@zahT3`。换名字之前先问用户，发布说明里写明"基于 zahT3 的《China》"。剪法和 There’s / more to / discover 借自 Anthropic 的 Opus 5.5 发布片，照 [README.md](README.md) 写明。
10. **节奏和声音交给人判断。** agent 没法按正常速度连着声音看片。凡是标"停"的地方，把图或数字交给用户，等用户回话再往下做。

## 仓库和环境

- 仓库根目录下有 `china-v4/`（只有 Codex 写的字幕字形 `lettering.py`）和 `china-v5-claude/`（工程）。**命令都在 `china-v5-claude/` 下跑。** 代码按相对路径找 `../china-v4/lettering.py`，配乐还要找 `../china-v2/guqin.wav` 和 `../china-v3/drums.wav`（本仓库没有，见"开工前要用户补的"第 3 条）。
- Python 3.11 加 [requirements.txt](requirements.txt)；ffmpeg；Blender 5.1.2（Cycles）。
  - 命令里的 `blender` 指 Blender 的命令行程序，macOS 上是 `/Applications/Blender.app/Contents/MacOS/Blender`。
  - 带 `python3 -I` 的命令照原工程的写法。`-I` 会忽略 `pip install --user` 装的包；如果包是这样装的，去掉 `-I` 或改用虚拟环境。
- 字体：`lettering.py` 和 `v98.py` 的署名用 macOS 的 `/System/Library/Fonts/Times.ttc`。别的系统要换成 Times 类字体，字形会变，先问用户用哪个。
- macOS 加 Homebrew：原工程跑渲染器时有时带 `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`。不加能跑就不加。
- 生成工具：
  - Seedream 出图、Seedance 图生视频：[gen/ark.py](china-v5-claude/gen/ark.py)，用法见文件头。它不传 seed，同一提示词每次结果不同。
  - GPT Image：`plates/gen.sh`、`plates7/gen.sh`。它们调用环境变量 `CODEX_IMG` 指向的命令，调用方式是 `CODEX_IMG <out.png> <prompt>`。作者用的是本机脚本，没有收录；向用户要一个同样接两个参数的出图命令。
  - Lyria：[audio/v10/lyria_request.py](china-v5-claude/audio/v10/lyria_request.py)，每次调用记进 `audio/v10/ledger.jsonl`，累计超过 2.32 美元自动停。它先记账、后写文件，不会自己建输出目录。
- 原片用的模型 ID 写在 `gen/ark.py` 和 `gen/videos*.json` 里。某个 ID 下线了就停下问用户换哪个，换了记进 README。
- 先建好脚本不会自己建的目录：`mkdir -p out study gen/first dl/qianli_hi audio/v11/gen`。
- `gen/firstframes.py` 不用：它按 V6 的剪辑表走，会去读这次不生成的底图。首帧按第 6 步做。

## 开工前要用户补的

1. 两个 key，加上 `CODEX_IMG` 出图命令。
2. 千里江山图扫描（只有第 6 镜要用）：Wikimedia Commons 的 [`王希孟千里江山图卷.png`](https://commons.wikimedia.org/wiki/File:%E7%8E%8B%E5%B8%8C%E5%AD%9F%E5%8D%83%E9%87%8C%E6%B1%9F%E5%B1%B1%E5%9B%BE%E5%8D%B7.png)。
   - 153,767×6,110，1,986,797,763 字节，公版，SHA-1 `3215e004e55d19ea5f9ddda7d20f4f566dd12b29`（已验证：Commons API，2026-12-04）。下载后先核对 SHA-1。
   - 裁出第 19,230–32,700 列（全高），存成 `dl/qianli_hi/hill_19230_32700.png`（13,470×6,110）：
     ```bash
     python3 -c "import cv2 as cv; im=cv.imread('王希孟千里江山图卷.png',cv.IMREAD_COLOR); cv.imwrite('dl/qianli_hi/hill_19230_32700.png',im[:,19230:32700])"
     ```
     这条命令没有在原图上跑过。整张解码约 2.8 GB 内存，像素数在 OpenCV 默认上限之内（推算）。用 PIL 的话要先设 `Image.MAX_IMAGE_PIXELS=None`。
   - 裁对了的话，`cv.imread(裁片,cv.IMREAD_COLOR).tobytes()` 的 MD5 是 `8b97cbe4c7e15a6d6423655c1221d35b`（已验证：原工程的裁片）。
   - `gen/qianli_wash2.py` 还要读同目录下的 `locate.json`。它在原工程里和裁片一起生成，没有收录。脚本只用其中的 `hx`、`hy`（山顶在裁片里的大致位置），照原样建：
     ```json
     {"hx": 8158.798393956071, "hy": 2570.0187499999997, "old_scale": 1.8609, "fx": 0.2599647518648345, "fy": 0.2618657937806874, "loc": [1653, 379]}
     ```
3. 配乐的两条音频 `china-v2/guqin.wav`、`china-v3/drums.wav`：作者用 Codex 调 Lyria 3 Clip 生成的，本仓库没有。`score_v11.py` 一加载就读古琴那条，缺了它整个脚本跑不起来。让用户选一种做法：
   - 换成别的古琴和堂鼓音频（要生成就用 `audio/v10/lyria_request.py` 另写提示词，先报价），再改 `audio/score_v11.py` 里取音的时间点。在脚本里搜 `QIN` 和 `V3` 能找到全部用处，例如第 569 行取 25.66 秒起的古琴低音 D2，第 584 行取 27.862 秒的一记堂鼓，30 记鼓都由它变调而来；
   - 不重做配乐，直接用本仓库 [Releases](https://github.com/zahT3/china/releases) 里成片（V9.14）的音轨，它和 V9.15 的音轨完全相同。合成时把第 12 步命令里的 `audio/score-v11-K27.wav` 换成成片文件，`-c:a aac -b:a 256k` 换成 `-c:a copy`。成片是 CC BY-NC 4.0，署名、非商业用途可以用。

## 做片顺序

括号里是逐镜清单的镜号。

1. **读剪辑表。** 下面这行应该打印 36 行，最后一镜从第 477 帧开始，长 99 帧：
   ```bash
   python3 -B -c "import cut_v915 as c; [print(r['shot'],r['start'],r['frames'],r['kind'],r.get('plate'),r.get('clip'),r.get('src')) for r in c.schedule()]"
   ```
2. **Blender 伞的参考图（24）。** 渲一帧，复制成 `gen/first/umbrella_blender_ref.png`。原片用的是哪一帧没有记录。
   ```bash
   blender -b --factory-startup --python blender/umbrella.py -- blender/umbrella_frames 0
   ```
3. **底图。** 先报价（规矩 1）：
   ```bash
   python3 gen/ark.py image gen/stills.json plates6 s01_wall_moon s02_chuanghua s03b_wheel s04_kiln s11_rubbing s12_lacquer s13_gong s14_fast s15_fan s17_armillary drum3
   python3 gen/ark.py image gen/stills9.json plates9 hs3_i jade4_b umb_b ind2_d go3_d tr4_d
   python3 gen/ark.py image gen/stills910.json plates9 luo_b
   python3 gen/ark.py image gen/stills911.json plates9 type_d
   python3 gen/ark.py image gen/stills98.json plates9 bam_a
   plates/gen.sh ink cablebridge tiehua robe2 dragon2 dunhuang2 panda2 xiaolongbao celadon2 opera tiangong qinghua_dish
   plates7/gen.sh horse thermal
   ```
   - `gen/stills*.json` 里前缀相同的键（如 `hs3_a` … `hs3_i`）用同一条提示词。原片每条出几张再挑一张；多跑同前缀的键就是多出候选，每张都要钱。
   - 挑中的不是表里那个名字时，把它复制成表里的名字（如 `plates9/hs3_i.png`），后面的命令和剪辑表就都不用改。
   - **停：** 把候选拼成对照图给用户挑。
4. **锁弧，第一遍（原图）。** `lock.py` 把结果并进 `lock.json`，再出一张 `study/lock.jpg`。一定列出名字；不带参数时它会按 `HINT` 里的全部名字跑，读到没生成的图就报错。
   ```bash
   python3 lock.py plates6/s01_wall_moon plates6/s02_chuanghua plates6/s03b_wheel plates6/s04_kiln plates6/s11_rubbing plates6/s12_lacquer plates6/s13_gong plates6/s14_fast plates6/s15_fan plates6/s17_armillary plates6/drum3 plates9/hs3_i plates9/jade4_b plates9/umb_b plates9/ind2_d plates9/go3_d plates9/tr4_d plates9/luo_b plates9/type_d plates9/bam_a plates7/horse plates7/thermal ink cablebridge tiehua robe2 dragon2 dunhuang2 panda2 xiaolongbao celadon2 opera
   ```
   - 黄线要贴在真正的那道弧上。抓错了，就在 `lock.py` 的 `HINT` 里给这张图加搜索窗口（弧顶高度范围、下垂范围），再跑一次。
   - 不重新生成的条目（第 6 镜的 `plates9/qianli_dome`）保留原来的。
   - **停：** 给用户看 `study/lock.jpg`。
5. **三张手工图，然后锁第二遍。** 做法见"原工程没留脚本的图"，平移量从第一遍的 `lock.json` 算。做完：
   ```bash
   python3 lock.py plates9/ind2_d_framed plates9/jade4_b_framed tiangong_centred
   ```
   **停：** 给用户看三张图和新的 `study/lock.jpg`。
6. **剪辑表和首帧。**
   - 先建 `cut_r1.py`，照规矩 7 原样抄，参数暂时不改。
   - 再做 11 张"取景"首帧和 2 张"原尺寸下移"首帧（下一节）。看首帧上的弧顶是不是在 50.5%；不是，就改 `cut_r1.py` 里这一镜的 `dc`、`xv`、`sag`、`smax`，重做这一张。
   - **视频和逐帧镜头的这四个参数，从这里起就定了。** 片段里的弧来自首帧，字幕沿取景算出的弧排，两边要对得上。之后再改，就要重做首帧和视频。
   - 最后让 Seedream 改出 FAST 的首帧（16）。先报价（1 张，¥0.30）：
     ```bash
     python3 gen/ark.py image gen/stills910.json gen/stills910 fastfix_a
     ```
   - **停：** 给用户看全部首帧。
7. **视频。** 先报价，然后：
   ```bash
   python3 gen/ark.py video gen/videos.json gen/video v01_wall_moon v03_wheel v04_kiln v_drum v_horse
   python3 gen/ark.py video gen/videos98.json gen/video v98_window v98_go v99_indigo
   python3 gen/ark.py video gen/videos9.json gen/video v9b_huangshan v9_umbrella_turn v9c_terrace
   python3 gen/ark.py video gen/videos910.json gen/video v910_fast
   python3 gen/ark.py video gen/videos911.json gen/video v911_type v911_luo
   ln -s v910_fast.mp4 gen/video/v915_fast.mp4
   ln -s v911_type.mp4 gen/video/v915_type.mp4
   ```
8. **查卡顿、重排帧、做逐帧镜头。**
   - 每段都跑 `python3 analysis/cadence.py gen/video/<clip>.mp4` 和 `python3 gen/clipcheck.py <clip>`。后者出 `study/clip-<clip>.jpg`，量弧离开那条线多远。
   - 传给 `retime.py` 和 `fillgaps.py` 的相位，用 cadence 打印的 retime 相位，也就是 cadence 相位减一（模 4）。原片在这里错过一次，见教程第 6 节。
   - 第 5、6、7、11、16、24 镜的命令见逐镜清单。原片的参数是按原片段量的；新片段要重量，尤其是 `evenspeed.py` 的带状区域。
   - 重排后相位比应在 0.9–1.1 之间（原片修好后是 0.92–1.06 和 0.99–1.01）。
   - 原片只重排了这几镜，其余视频镜头按生成的原样用。例如第 1 镜量出 2.01 倍的跳步，但每步只有 0.61 像素，没有处理。新片段在别的镜头上量出明显卡顿时，告诉用户，由用户决定要不要也重排。重排的话，把那一镜改成 `kind='frames'`，`src` 指向重排结果，加 `first=0, dy=0`。
9. **Blender 青花盘（20）。** 把 `plates/qinghua_dish.png`（1254×1254）放大一倍成 `blender/dish_tex.png`（2508×2508）。原作的放大方法没有记录，用 Lanczos 即可。然后：
   ```bash
   blender -b --factory-startup --python blender/qinghua.py -- blender/dish_tex.png blender/qinghua_frames
   ```
10. **调剪辑表，出样张。** 在 `cut_r1.py` 里按新素材调：
    - `inp`：视频镜头从片段第几帧开始；
    - `vz`：视频绕锚点放大；
    - `dy`：逐帧镜头整体下移的像素；
    - `vpush`：视频慢推；
    - 静帧和代码镜头的 `dc`、`xv`、`sag`、`smax`。

    然后出样张：
    ```bash
    python3 v98.py --cut cut_r1 --sheet 0 55 80 105 130 155 167 179 191 204 216 229 241 254 266 279 303 316 322 328 353 365 376 390 401 413 424 430 435 440 445 451 456 461 466 477
    ```
    出来的是 `study/v98-sheet.jpg`，每张左边的黄色刻度是 50.5% 那条线。**停：** 给用户看。
11. **出无声片。**
    ```bash
    python3 v98.py --cut cut_r1 --name r1
    ```
    出来的是 `out/r1-silent.mp4` 和 `timeline-r1.json`。**停：** 请用户看片。
12. **配乐和合成。** 配乐见后面"配乐"一节。合成：
    ```bash
    ffmpeg -v error -y -i out/r1-silent.mp4 -i audio/score-v11-K27.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart out/China-R1.mp4
    ```
    `export8.sh` 读的是旧配乐 `score-v6.wav`，本仓库没有它的生成脚本，复刻不用它。

## 逐镜清单（V9.15）

"读的文件"是渲染时真正打开的素材，是 2026-12-04 在原工程上逐镜渲染一帧记下来的。底图在 `gen/stills*.json` 的用 Seedream 5.0 pro，在 `plates*/prompts.json` 的用 GPT Image。"首帧：取景"和"首帧：原尺寸下移"的意思见下一节。

| 镜 | 起始帧+长度 | 画面 | 读的文件 | 怎么来 |
|---|---|---|---|---|
| 1 | 0+55 | 长城满月、提灯人 | `gen/video/v01_wall_moon.mp4` | 底图 `plates6/s01_wall_moon`（stills.json）→ 首帧：取景 → Seedance 2.5 1080p 4 秒（videos.json） |
| 2 | 55+25 | 窗纸、枝影 | `gen/video/v98_window.mp4` | `plates6/s02_chuanghua`（stills.json）→ 首帧：取景 → 2.0 mini 720p 4 秒（videos98.json） |
| 3 | 80+25 | 拉坯 | `gen/video/v03_wheel.mp4` | `plates6/s03b_wheel` → 首帧：取景 → 2.5 1080p（videos.json） |
| 4 | 105+25 | 窑火 | `gen/video/v04_kiln.mp4` | `plates6/s04_kiln` → 首帧：取景 → 2.5 1080p（videos.json） |
| 5 | 130+25 | 靛蓝在湿布里洇开 | `gen/retimed/v912_indigo/` | `plates9/ind2_d`（stills9.json）→ 手工图 `ind2_d_framed` 当首帧 → `v99_indigo` 2.0 mini（videos98.json）→ `python3 -I gen/indigo912.py 9 .008` |
| 6 | 155+12 | 千里江山图洇色 | `gen/qianli_wash2/` | 公版扫描裁片 → `python3 -I gen/qianli_wash2.py` |
| 7 | 167+12 | 转轮字盘 | `gen/retimed/v915_type/` | `plates9/type_d`（stills911.json）→ 首帧：取景 → `v911_type` 2.0 mini（videos911.json）→ `python3 gen/evenspeed.py v915_type 0 12 420 510 420 860` |
| 8 | 179+12 | 黄山林冠、云海 | `gen/video/v9b_huangshan.mp4` | `plates9/hs3_i`（stills9.json）→ 首帧：原尺寸下移 → 2.0 mini（videos9.json） |
| 9 | 191+13 | 罗盘 | `gen/video/v911_luo.mp4` | `plates9/luo_b`（stills910.json）→ 首帧：取景 → 2.0 mini（videos911.json） |
| 10 | 204+12 | 玉璧 | `plates9/jade4_b_framed.png` | `plates9/jade4_b`（stills9.json）→ 手工图 |
| 11 | 216+13 | 画像砖驿马 | `gen/retimed/v_horse/` | `plates7/horse`（plates7/prompts.json）→ 首帧：取景 → 2.0 mini（videos.json）→ `python3 gen/fillgaps.py v_horse 34 13 <相位>` |
| 12 | 229+12 | 剔红 | `plates6/s12_lacquer.png` | stills.json |
| 13 | 241+13 | 拓片 | `plates6/s11_rubbing.png` | stills.json |
| 14 | 254+12 | 铜锣 | `plates6/s13_gong.png` | stills.json；锣击涟漪是代码 |
| 15 | 266+13 | 围棋落子 | `gen/video/v98_go.mp4` | `plates9/go3_d`（stills9.json）→ 首帧：取景 → 2.0 mini（videos98.json）。原片段第 40–50 帧新子叠在旧子上，所以 `inp` 是 75 |
| 16 | 279+24 | 天眼 FAST | `gen/retimed/v915_fast/` | `plates6/s14_fast` → 首帧：取景，存成 `gen/first/v98_fast.png` → Seedream 改成 `fastfix_a`（stills910.json）→ `v910_fast` 2.0 mini（videos910.json）→ `python3 gen/retime.py v915_fast 40 24 <相位>` |
| 17 | 303+13 | 团扇 | `plates6/s15_fan.png` | stills.json |
| 18 | 316+6 | 浑仪线稿 | `plates6/s17_armillary.png` | stills.json；线稿是代码从底图画的 |
| 19 | 322+6 | 浑仪 | 同上 | 同上 |
| 20 | 328+25 | 青花盘 | `blender/qinghua_frames/` | `plates/qinghua_dish` → `dish_tex.png` → `blender/qinghua.py` |
| 21 | 353+12 | 墨 | `plates/ink.png` | plates/prompts.json；运笔是代码 |
| 22 | 365+11 | 斜拉桥车灯光轨 | `plates/cablebridge.png` | plates/prompts.json；光轨是代码 |
| 23 | 376+14 | 堂鼓 | `gen/video/v_drum.mp4` | `plates6/drum3`（stills.json）→ 首帧：取景 → 2.5 1080p（videos.json） |
| 24 | 390+11 | 油纸伞 | `gen/retimed/v9_umbrella_turn/` | Blender 伞一帧 → Seedream 重画成 `plates9/umb_b`（stills9.json）→ 首帧：取景 → 2.0 mini（videos9.json）→ `gen/evenspeed.py` 理匀转速，出 11 帧。原片重排后每帧转 12.2–12.3 像素（原工程的工作记录），起始帧和带状区域没有记录 |
| 25 | 401+12 | 热像紫砂壶 | `plates7/thermal.png` | plates7/prompts.json；热像动画是代码 |
| 26 | 413+11 | 打铁花 | `plates/tiehua.png` | plates/prompts.json；火星是代码 |
| 27 | 424+6 | 龙袍 | `plates/robe2.png` | plates/prompts.json |
| 28 | 430+5 | 舞龙、余烬 | `plates/dragon2.png` | plates/prompts.json；余烬是代码 |
| 29 | 435+5 | 敦煌彩条 | `plates/dunhuang2.png` | plates/prompts.json |
| 30 | 440+5 | 毛竹断面 | `plates9/bam_a.png` | stills98.json |
| 31 | 445+6 | 熊猫 | `plates/panda2.png` | plates/prompts.json |
| 32 | 451+5 | 小笼包 | `plates/xiaolongbao.png` | plates/prompts.json；蒸汽是代码 |
| 33 | 456+5 | 青瓷 | `plates/celadon2.png` | plates/prompts.json |
| 34 | 461+5 | 点翠 | `plates/opera.png` | plates/prompts.json |
| 35 | 466+11 | 天宫 | `plates/tiangong_centred.png` | `plates/tiangong`（plates/prompts.json）→ 手工图；空间站移动是代码 |
| 36 | 477+99 | 梯田、片名 | `gen/video/v9c_terrace.mp4` | `plates9/tr4_d`（stills9.json）→ 首帧：原尺寸下移 → Seedance 2.0 1080p 5 秒（videos9.json） |

字幕：There’s 279–327 帧，more to 328–375，discover 376–476，China 477–575；署名 `@zahT3` 从第 514 帧起 18 帧淡入。`cut_v915.py` 从 `cut_v914.py` 沿用这些设置。

## 原工程没留脚本的图

下面这些是在会话里用一次性命令做的，没有存成脚本。原片的数字是 2026-12-04 拿成品和底图比对量出来的。新底图的弧不在同一位置，要按自己的 `lock.json` 算，原片的数字只作参照。

记号：W、H 是底图宽高；`xv, yv` 是弧顶在底图里的位置（占宽、高的比例），由 `lock.vertex(json.load(open('lock.json'))[名字]['arc'])` 得到。

- **首帧：取景**（11 张）：把底图按片中取景（`v5b.framing`）变换成 1920×1080，不调色，弧顶正好落在 50.5%，存成 `gen/first/<片段名>.png`。照 [gen/first98.py](china-v5-claude/gen/first98.py) 做：复制一份，`import v9` 之前先 `import cut_r1` 并设 `sys.modules['cut_v9']=cut_r1`，再把 `(start,name)` 换成这 11 对：
  `(0,'v01_wall_moon')`、`(55,'v98_window')`、`(80,'v03_wheel')`、`(105,'v04_kiln')`、`(167,'v911_type')`、`(191,'v911_luo')`、`(216,'v_horse')`、`(266,'v98_go')`、`(279,'v98_fast')`、`(376,'v_drum')`、`(390,'v9_umbrella_turn')`。
- **首帧：原尺寸下移**（8、36）：底图保持 2048×1152，整体下移 `round((0.505 − yv) × H)` 像素，存成 `gen/first/v9b_huangshan.png`、`gen/first/v9c_terrace.png`。
  - 原片 `tr4_d` 下移 25 px，和这个算法一致。
  - 原片 `hs3_i` 下移了 121 px，比算出来的 104 px 多，弧顶落在 52.0%。为什么这样做没有记录。
- `plates9/ind2_d_framed.png`（5）：以左上角为原点放大 s 倍，再平移 `(0.5W − s·xv·W, 0.505H − s·yv·H)`，尺寸不变。原片 s = 1.3865（怎么选的没有记录），平移 (−395, 1) px，弧顶落在 (50%, 50.5%)。
- `plates9/jade4_b_framed.png`（10）：下移 `round((0.505 − yv) × H)` 像素，原片是 173 px。上方空出来的地方补暗底。
- `plates/tiangong_centred.png`（35）：在黑底上把空间站挪到水平正中（原片从偏右挪过来，略往上），原处补黑；地球不动。

## 配乐

定稿 score23 的命令是 `python3 -I audio/score_v11.py K27`，输出 `audio/score-v11-K27.wav`。它读 8 条 Lyria 素材，外加 `china-v2/guqin.wav` 和 `china-v3/drums.wav`（本仓库没有，见"开工前要用户补的"第 3 条）。

8 条都是 Lyria 3 clip（`--clip`，每条 0.04 美元，共 0.32 美元，先报价）。种子抄自原工程的调用记录（记录本身没有收录）：

| 素材 | 提示词 | 种子 |
|---|---|---|
| `zheng1` | `audio/v11/prompt_zheng.txt` | 91 |
| `sheng1` | `audio/v11/prompt_sheng.txt` | 81 |
| `bell3` | `audio/v11/prompt_bell2.txt` | 111 |
| `luogu1` | `audio/v11/prompt_luogu.txt` | 131 |
| `pipa1` | `audio/v11/prompt_pipa.txt` | 141 |
| `gong2` | `audio/v11/prompt_gong.txt` | 122 |
| `jinghu1` | `audio/v11/prompt_jinghu.txt` | 321 |
| `qya3` | `audio/v11/prompt_qy_a.txt` | 303 |

```bash
python3 -I audio/v10/lyria_request.py --clip audio/v11/prompt_zheng.txt zheng1 91 --out audio/v11/gen
```

- 同样的种子能不能出同样的声音，没有验证过。
- `score_v11.py` 读 `<素材名>.mp3`。脚本按返回内容定扩展名，原工程拿到的都是 mp3。如果存成了 `.wav`，先转：`ffmpeg -i audio/v11/gen/zheng1.wav audio/v11/gen/zheng1.mp3`。
- `score_v11.py` 按原素材里的具体时间取音，例如 `ZN` 表里古筝每个音的起点、钟在 22.80 秒的那一下、锣鼓每一击的时间。素材是新生成的，就要重找这些时间，再改脚本里对应的表。打击乐和钟用 `audio/v11/strokes.py` 找，旋律用 `audio/v11/notes.py`，整条素材看 `audio/v11/pick.py`。
- **停：** 配乐只能由用户听了定。

## 验收

agent 自己能量的：

- 无声片 1920×1080、24 fps、576 帧：
  ```bash
  ffprobe -v error -select_streams v -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames -of csv=p=0 out/r1-silent.mp4
  ```
- `timeline-r1.json` 里 36 镜的起始帧和逐镜清单一致。
- 每镜弧顶在 50.5%：看 `study/lock.jpg`（底图）、`study/clip-*.jpg`（片段）和 `study/v98-sheet.jpg`（成片样张）。`analysis/linecheck.py` 和 `cutsheet.py` 要读未收录的参考片镜头表 `china-reference/analysis/shots.json`，复刻时跑不了。
- 卡顿：重排后的片段跑一遍 `analysis/cadence.py`，相位比在 0.9–1.1。

要用户判断的：底图挑选、手工图、锁弧结果、首帧、样张、整片节奏、配乐。

## 费用估算（推算）

单价取自 [china-v5-claude/README.md](china-v5-claude/README.md) 的"费用"一节，是 2026 年 11 月的官方价格，开工前先核对现价。每样只出一次、不重试：

| 项 | 数量 | 单价 | 合计 |
|---|---|---|---|
| Seedream 5.0 pro，2560×1440 | 11 张 | ¥0.60 | ¥6.6 |
| Seedream 5.0 pro，2048×1152 及以下 | 10 张 | ¥0.30 | ¥3.0 |
| Seedance 2.5，1080p，4 秒 | 4 段 | 约 ¥15.1 | 约 ¥60.5 |
| Seedance 2.0 mini，720p，4 秒 | 9 段 | 约 ¥2.0 | 约 ¥18.1 |
| Seedance 2.0，1080p，5 秒 | 1 段 | 约 ¥12.4 | 约 ¥12.4 |
| Lyria 3 clip | 8 条 | $0.04 | $0.32 |
| GPT Image | 14 张 | 看用户的账户 | 无法估 |

- 合计约 ¥100.6，加 $0.32，不含 GPT Image。
- 像原片那样每张底图出 4 张挑 1 张，约多 ¥29。
- 更省的选项：5 段 1080p 视频全换成 2.0 mini 720p，视频部分从约 ¥91 降到约 ¥29。画质会差一些，要用户决定。
