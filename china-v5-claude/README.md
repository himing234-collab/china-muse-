# China V6（Claude）

> 收录说明：这是原工程的工作记录。文中提到的 `out/`、`plates*/`、`gen/video/`、`audio/*.wav` 等媒体文件都没有收录，见 [../EXCLUDED.md](../EXCLUDED.md)。文中的"你"指作者 zahT3。

V6 重做了整片画面 0–19.875 秒（第 0–477 帧），片名镜头（第 477–576 帧）换成新的梯田和真人行走的镜头，配乐在第四版的同一批音轨上重新混音。字幕文字和出字帧号仍按第四版（279、328、378、477）。

## 看片

- `out/China-V6-claude.mp4`：本稿，配新混音。
- `out/China-V6-claude-V4music.mp4`：同一画面配第四版原配乐，用来单独比较音乐的变化。
- `out/China-V4-vs-V6-compare.mp4`：上 V4、下 V6，24 秒全片，配新混音。
- `out/China-V61-claude.mp4`：V6.1，在 V6 上给中段的静止镜头加了镜头移动和光的变化（见差距分析的“静止镜头”一节）。
- `out/China-4way-motion.mp4`：Opus、Fable、V5b、V6 上下四行，每行下面是动静条（橙色 = 镜头里有东西在动，灰色 = 静止，白线 = 剪点），右上角圆点同理。四行都从 0 秒起、按各自原速播放；声音是 V6 的。
- `out/China-V6-vs-V61-motion.mp4`：V6 与 V6.1 上下对照，同样带动静条。
- `out/China-V7-claude.mp4`：V7，中段（6.5–13.7 秒）换成九种不同“看法”的画面，每镜各有自己的动作；另把 15.2 秒的桥改成车流光轨、16.7 秒换成热像。
- `out/China-V82-claude.mp4`：**V8.2** = V8.1 再修画马的跳帧：取片段第 34–44 帧，按 30 fps 原始节拍播放（0.8 倍速），只重建被丢掉的 2 帧（`gen/fillgaps.py`）。`out/China-V4-vs-V82-compare.mp4` 与 V4 对照。
- `out/China-V83-claude.mp4`：**V8.3** = V8.2 修四个剪点：15.67 秒“discover”改在剪点上出现（原来晚 2 帧）；团扇下移，扇框落回那条线，不再压住“There’s”；拉坯放大 1.06 倍、窑火放大 1.10 倍，泥顶和窑口落回那条线。审查过程见 `差距分析.md` 末节。`out/China-V82-vs-V83-compare.mp4` 上下对照。
- `out/China-V915-claude.mp4`：**V9.15** = V9.14 修两段重建错了的片段（2026-12-02 做幕后片时量出来的）。V9.10 的天眼和 V9.11 的字盘把 `analysis/cadence.py` 报的相位（2）直接传给了 `gen/retime.py`，但 cadence 把"n→n+1 这一步翻倍"记作 (n+1)%4，retime 要的是 n%4，差一帧，所以两段重建后反而成了"快快慢慢"（相位比 1.5/1.55/0.43/0.68 和 1.78/1.24/0.47/0.79）。现在天眼按相位 1 重建，0.92–1.06；字盘原片本身不是丢帧，而是每 4 帧速度在 0.7–1.2 倍之间摆，改用 `gen/evenspeed.py` 按顶排活字的位移等速重采样，0.99–1.01。逐帧对比：只有字盘 170–178 帧、天眼 279–302 帧变了，其余最大差 1.06/255。`cadence.py` 现在同时打印 retime 要用的相位。`out/China-V915-score23.mp4` 配 score23；`out/China-V914-vs-V915-compare.mp4` 上下对照。出片：`python3 gen/retime.py v915_fast 40 24 1`，`python3 gen/evenspeed.py v915_type 0 12 420 510 420 860`（`gen/video/v915_*.mp4` 是指向原片段的链接），`python3 v98.py --cut cut_v915 --name v915`，`./export8.sh v915 v914`。¥0。
- `out/China-V914-claude.mp4`：**V9.14** = V9.13 的署名改成发 TikTok / X 用的 `@zahT3`：字距放宽 0.07 em，字号 30 → 40 px（手机竖着看横片时约 8 pt）。`out/China-V914-score23.mp4` 配 score23。不带 @ 的是 V9.13。出片：`python3 v98.py --cut cut_v914 --name v914` 后 `./export8.sh v914 v913`。
- `out/China-V913-claude.mp4`：**V9.13** = V9.12 加署名。片尾“China”下方水面里一行小字 zahT3（Times，30 px，和片名同一字体），21.4 秒起用 0.75 秒淡入，停到片尾。参数在 `cut_v913.py` 的 `CREDIT`；没有 `CREDIT` 的旧剪辑不受影响。`out/China-V913-score23.mp4` 是同一画面配 score23。出片：`python3 v98.py --cut cut_v913 --name v913` 后 `./export8.sh v913 v912`。
- `out/China-V912-claude.mp4`：**V9.12** = V9.11 重做 5.42 秒的靛蓝，让弧保持干净：染迹只走原来一半的距离（源片段 1–9 帧，原来 0–18 帧），中间帧用光流插出来（不再两帧叠化），逐帧锐化到同一清晰度（`gen/indigo912.py`）。没有新生成，¥0。`out/China-V911-vs-V912-compare.mp4` 上 V9.11、下 V9.12；`out/China-V912-score23.mp4` 是同一画面配 score23。出片：`python3 -I gen/indigo912.py 9 .008`，`python3 v98.py --cut cut_v912 --name v912`，`./export8.sh v912 v911`。
- `out/China-V911-claude.mp4`：**V9.11** = V9.10 的两张新静帧换成会动的片段。6.96 秒字盘换成更近的一张（三排字，字更大，`plates9/type_d`），慢转；7.96 秒罗盘盘面转、磁针不动。两段都是 Seedance 2.0 mini 从成片取景的首帧生成（`gen/first/v911_*.png`、`gen/videos911.json`），字盘片段有丢帧抖动，经 `gen/retime.py v911_type 0 12 2` 重排。`out/China-V910-vs-V911-compare.mp4` 上 V9.10、下 V9.11。出片：`python3 v98.py --cut cut_v911 --name v911` 后 `./export8.sh v911 v910`。
- `out/China-V910-claude.mp4`：**V9.10** = V9.9 加两镜、重做 FAST，共 36 镜。6.96 秒转轮字盘（木活字）、7.96 秒罗盘，各占一拍，时间分别从千里江山图和黄山让出（两镜各剩一拍）。11.62 秒 FAST 改成真实结构：六塔六索吊着馈源舱（先用 Seedream 改首帧 `gen/stills910/fastfix_a.png`，再用 Seedance 2.0 mini 生成，片段有丢帧抖动，经 `gen/retime.py v910_fast 40 24 2` 重排）。`out/China-V99-vs-V910-compare.mp4` 上 V9.9、下 V9.10。出片：`python3 v98.py --cut cut_v910 --name v910` 后 `./export8.sh v910 v99`。
- `out/China-V99-claude.mp4`：**V9.9** = V9.8 重做 5.42 秒的靛蓝：重新生成一段染迹真的在走的片段（Seedance 2.0 mini，`gen/video/v99_indigo.mp4`），取前 18 帧按 0.75 倍速用，画面下移 1%，让染迹的前沿在镜头中段越过那条线（`gen/indigo99.py`）。`out/China-V98-vs-V99-compare.mp4` 上 V9.8、下 V9.9。出片：`python3 v98.py --cut cut_v99 --name v99` 后 `./export8.sh v99 v98`。
- `out/China-V98-claude.mp4`：**V9.8** = V9.7 按 11 月 30 日的审片改七处（见 `差距分析.md` 的“V9.8 实施结果”）：2.29 秒的窗花、11.08 秒的围棋、11.62 秒的天眼换成真视频（枝影在窗纸上摇、落子后抬手、雾在峰林间流）；6.46 秒的千里江山图换成 153,767 像素宽的高清扫描并拉近；18.33 秒的竹林石桥换成毛竹断面；删掉 19.67 秒的梯田线稿，天宫的地球直接切梯田；字沿每一镜自己的弧线排。`out/China-V97-vs-V98-compare.mp4` 上 V9.7、下 V9.8（对照只对上一版，看得出这一轮改了什么）。出片：`python3 v98.py --name v98` 后 `./export8.sh v98 v97`。仍是 `score-v6` 配乐。
- **旧版本的成片已移出工程**（2026-11-30 清理磁盘），只留 V8.3、V9.7、V9.8。
- `out/China-V97-claude.mp4`：**V9.7** = V9.6 把 6.46 秒的千里江山图从“推镜放大”改成在绢上渲染：剪点那一刻山顶的石青已经湿在绢上，接住前一镜靛蓝的弧；颜色再像湿颜料一样往外洇，墨点的树先出、颜色后到、由淡转深（`gen/qianli_wash.py`，只用原画自己的像素和画上的空白绢，不花钱）。`out/China-V83-vs-V97-compare.mp4` 上 V8.3、下 V9.7。出片：`python3 v9.py --name v97` 后 `./export6.sh v97`。
- `out/China-V96-claude.mp4`：**V9.6** = V9.5 改两处：5.42 秒的靛蓝换成一滴靛蓝在湿棉布里沿经纬线平着化开（V9.5 那版纤维竖在布上，不合常理）；6.46 秒的千里江山图去掉卷轴展开，青山的弧从第一帧起就落在线上，只留 4% 的慢推。`out/China-V83-vs-V96-compare.mp4` 上 V8.3、下 V9.6。出片：`python3 v9.py --name v96` 后 `./export6.sh v96`。
- `out/China-V95-claude.mp4`：**V9.5** = 按 11 月 30 日的意见：全片调浓（每镜按色度加“自然饱和度”，浓色压深一点；泥坯、拓片、线稿、墨这几镜保持黑白，留出浓淡交替）；5.42 秒换成靛蓝顺着棉纤维往上爬的特写，8.50 秒换成暗底里自己发光的深绿玉缘，11.08 秒的围棋换成撑满全幅的黑子、后面有棋盘和一白两黑。`out/China-V83-vs-V95-compare.mp4` 上 V8.3、下 V9.5。出片：`python3 v9.py --name v95` 后 `./export6.sh v95`。仍是 `score-v6` 配乐。
- `out/China-V94-claude.mp4`：**V9.4** = V9.3 重拍 11.08 秒的围棋：长焦贴着棋盘拍一颗哑光黑云子，顶边就是那道弧；上半幅是镜头本身虚化的浅色棋盘，去掉了代码加的虚化（`dof`）。`out/China-V83-vs-V94-compare.mp4` 上 V8.3、下 V9.4。出片：`python3 v9.py --name v94` 后 `./export6.sh v94`。
- `out/China-V93-claude.mp4`：**V9.3** = V9.2 重做片尾梯田：一块宽田在前景当镜子，水面上下都是粉色天光和云；远处的细田埂就是那道弧，后面是雾里的梯田。农人在右半边沿田埂往右走（从画宽 72% 到 86%），和开场长城上提灯人同一方向。`out/China-V83-vs-V93-compare.mp4` 上 V8.3、下 V9.3。出片：`python3 v9.py --name v93` 后 `./export6.sh v93`。
- `out/China-V92-claude.mp4`：**V9.2** = 把 V9 丢掉的匹配剪辑接回来。V9 的画、山、梯田为了“像真的”，线跟着地形走，成了锯齿和斜线，剪点上接不住。V9.2 让每镜的主体本身就是那道弧：6.46 秒用千里江山图卷首一座浑圆的青山（原画实有）；7.46 秒是一座林冠浑圆的花岗岩山，云在山脚流；片尾是一座被梯田整圈包住的山，最高一层田埂就是那道弧，农人在右半边走在上面；16.25 秒的伞重新转起来（照片质感的伞生成旋转片段，`gen/evenspeed.py` 把转速理匀）。`out/China-V83-vs-V92-compare.mp4` 上 V8.3、下 V9.2。出片：`python3 v9.py --name v92` 后 `./export6.sh v92`。
- `out/China-V91-claude.mp4`：**V9.1** = V9 把 16.25 秒的伞换成照片质感：Blender 模型的一帧做结构参考，Seedream 重画成真照片（`plates9/umb_b.png`），伞不转。`out/China-V83-vs-V91-compare.mp4` 上 V8.3、下 V9.1。出片：`python3 v9.py --name v91` 后 `./export6.sh v91`。
- `out/China-V9-claude.mp4`：**V9** = V8.3 按 11 月 28 日观众意见改了六处：6.46 秒换成千里江山图原画（Wikimedia Commons 的公版扫描）；7.46 秒换成云海里的一列黄山峰林；8.50 秒换成更大的玉璧，玉缘平缓，接得上画马的线；16.25 秒的油纸伞改用 Blender 按真伞结构建模；17.67–19.4 秒快闪中偏艳的几镜往全片色彩收；片尾换成新梯田，农人在右半边继续往右走。`out/China-V83-vs-V9-compare.mp4` 上 V8.3、下 V9。审核和结果见 `差距分析.md` 末两节。
- `out/China-V81-claude.mp4`：**V8.1** = V8 把 16.25 秒的油纸伞换成真的绕伞柄旋转（Seedance 2.0 mini 生成，`gen/retime.py` 去掉了每 4 帧一次的跳帧）。`out/China-V4-vs-V81-compare.mp4` 与 V4 对照。
- `out/China-V8-claude.mp4`：**V8**，35 镜全部取自你在挑选页打了“喜欢”的镜头。`out/China-V4-vs-V8-compare.mp4` 与 V4 上下对照。
- `out/China-V71-claude.mp4`：V7.1 = V7 把 9.0 秒的木刻换成会奔跑的驿使画马（Seedance 2.0 mini 生成）。
- `out/China-4way-V71.mp4`：Opus、Fable、V6.1、V7.1 上下四行，带动静条。
- `out/China-4way-V7.mp4`：Opus、Fable、V6.1、V7 上下四行，带动静条。
- `out/China-V4-vs-V7-compare.mp4`、`out/China-V7-claude-V4music.mp4`：与 V4 对照、配旧配乐。
- 之前的 V5 / V5b / V6 成片仍在 `out/`，作对照。

## 挑选页

`python3 review/server.py` 后打开 http://localhost:8765。`review/build.py` 重新切全部镜头；评分存在 `review/ratings.json`。

## V9.8 工程

`cut_v98.py`（在 `cut_v9.py` 上改，`cut_v9.py` 停在 V9.7）/ `v98.py`（V9 的渲染器，加三样：片段可以带慢推 `vpush`；字沿每镜的弧线排；每到剪点释放缓存）。出片：`DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v98.py --name v98`，再 `./export8.sh v98 v97`（只出配 V6 音乐的成片和对上一版的对照，不再出 V4 音乐版）。

- **渲染器内存。** 旧渲染器把解码过的片段和底图全部留在内存里，一遍下来几个 GB，把这台 17 GB 内存的机器推进交换区，磁盘从 4 GB 掉到 0.4 GB。`v98.drop_caches` 在每个剪点清缓存，峰值约 1.2 GB。
- 三段新视频：首帧由 `python3 gen/first98.py` 按片中取景生成（`gen/first/v98_*.png`），提示词在 `gen/videos98.json`，成片在 `gen/video/v98_*.mp4`（Seedance 2.0 mini，720p，三段都没有跳帧）。围棋片段第 40–50 帧新子会叠在旧子上，所以取第 75 帧起。
- 毛竹断面：`plates9/bam_a.png`（Seedream 5.0 pro，2048×1152，提示词在 `gen/stills98.json`，四张候选 `bam_a–d`）。
- 千里江山图：Commons 的 `王希孟千里江山图卷.png`（153,767×6,110，1.99 GB，公版，SHA-1 与 Commons 公布的一致）。工程里只有裁出的一段 `dl/qianli_hi/hill_19230_32700.png`（扫描第 19,230–32,700 列）。`python3 -I gen/qianli_wash2.py` 生成 `gen/qianli_wash2/`。

## V9 工程

`cut_v9.py`（在 V8.3 的逐镜表上改六处）/ `v9.py`（V8 的渲染器，加每镜 `chroma` 色度系数，线稿镜头支持 `dy`）。出片：`DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v9.py --name v9` 后 `./export6.sh v9`。

- 新静帧在 `plates9/`（Seedream 5.0 pro，2048×1152，提示词在 `gen/stills9.json`）；新视频提示词在 `gen/videos9.json`。
- 千里江山图：`dl/qianli/qianli_full.jpg`（39,974×1,600，Commons 公版扫描）裁出的 `plates9/qianli_real.png`。
- 玉璧：`python3 gen/jade9.py .8`（V4 的透光扫光移植过来）。
- 油纸伞：`blender -b --factory-startup --python blender/umbrella.py -- blender/umbrella_frames`。
- 片尾梯田：Seedance 2.0 的片段有每 4 帧丢 1 帧的跳帧，用 `python3 gen/fillgaps.py v9_terrace 8 106 1` 补。

## V8 工程

`cut_v8.py` / `v8.py`（在 V7 上加了从旧版直接取帧的 `frames` 类镜头：`gen/v4batik/`、`gen/v4jade/`）。出片：`python3 v8.py --name v83` 后 `./export6.sh v83`。视频镜头可用 `vz=dict(s=,ay=)` 绕锚点放大（`s≥1`，不露边）。

## V6 工程

```bash
cd films/china/work/china-v5-claude
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 v6.py --name v61   # 画面 -> out/v61-silent.mp4（不加 --name 写 v6）
python3 audio/score_v6.py                                      # 配乐 -> audio/score-v6.wav
./export6.sh v61                                               # 合成成片、配旧配乐版、与 V4 的对照
```

- `cut_v7.py` / `v7.py`：V7 的逐镜表和渲染器（在 V6 上新增卷轴展开、偏光转台、甲骨灼裂、星图转动连线、热像、地出、锣击涟漪、横移、光轨、伞转、线稿由中心画开）。新底图在 `plates7/`（codex GPT Image 生成，提示词在 `plates7/prompts.json`）。出片：`python3 v7.py --name v71` 后 `./export6.sh v71`（V7.1）。
- `cut_v6.py`：全片逐镜表（35 镜）。底图、生成视频及其入点、弧度目标、缩放上限都在这里改。
- `v6.py`：渲染器，复用 `v5b.py` 的取景、调色、字幕和胶片质感；新增生成视频镜头、窗花透光、图纸线稿、伞面固定光照。
- `lock.py` / `lock.json`：每张底图的弧线位置。新底图在 `plates6/`。
- `gen/ark.py`：火山方舟 Seedream 生图、Seedance 2.5 图生视频。用法见文件头（key 从环境变量读，不落盘）。`gen/stills.json`、`gen/videos.json` 是全部提示词；`gen/first/` 是送进视频模型的首帧；`gen/video/*.json` 记录模型、种子和用量。
- `audio/score_v6.py`：V6 混音，读第四版的 `orchestra.wav`、第三版鼓、第二版古琴。
- `blender/qinghua.py`：青花盘 3D 镜头。
- `analysis/`：两支原片、V4、V5、V5b、V6 的测量脚本和结果。

## 费用（火山方舟，按官方价格表估算，以账单为准）

- Seedance 2.5，1080p，¥77/百万 token：6 段 4 秒 + 1 段 5 秒，共 1,423,575 token，约 ¥109.6。
- Seedream 5.0 pro，2560×1440（超过 2.61M 像素，¥0.60/张）：21 张，约 ¥12.6。
- Seedance 2.0 mini（`doubao-seedance-2-0-mini-260615`），720p，¥23/百万 token：画马 1 段 4 秒，87,300 token，约 ¥2.0。
- Seedance 2.0 mini：油纸伞 1 段 4 秒，87,300 token，约 ¥2.0。
- 11 月 28 日 V9：Seedream 5.0 pro 2048×1152 16 张（¥0.30/张），约 ¥4.8；Seedance 2.0 mini 720p 黄山 4 秒，87,300 token，约 ¥2.0；Seedance 2.0（`doubao-seedance-2-0-260128`）1080p 梯田 5 秒，245,025 token，约 ¥12.4。这一轮约 ¥19.2。V9.1 的伞：Seedream 4 张，约 ¥1.2。V9.2：Seedream 13 张出图（另有 6 张网络超时失败，是否扣费未知，最多 ¥1.8），约 ¥3.9；Seedance 2.0 mini 720p 两段（伞、黄山）约 ¥4.0；Seedance 2.0 1080p 梯田 5 秒约 ¥12.4。V9.2 约 ¥20.3。V9.3：Seedream 6 张约 ¥1.8，Seedance 2.0 1080p 梯田 5 秒约 ¥12.4，共约 ¥14.2。V9.4 的围棋：Seedream 4 张，约 ¥1.2。V9.5：Seedream 15 张（玉、靛蓝、围棋两批）约 ¥4.5，Seedance 2.0 mini 靛蓝 4 秒约 ¥2.0，共约 ¥6.5。V9.6 的靛蓝：Seedream 4 张约 ¥1.2，Seedance 2.0 mini 4 秒约 ¥2.0，共约 ¥3.2。
- 11 月 30 日 V9.8：Seedance 2.0 mini 720p 三段各 4 秒（窗花、围棋、天眼），各 87,300 token，约 ¥6.0；Seedream 5.0 pro 2048×1152 4 张（毛竹断面），约 ¥1.2。共约 ¥7.2，没有重试。
- 12 月 1 日 V9.9：Seedance 2.0 mini 720p 靛蓝 4 秒，87,300 token，约 ¥2.0。
- 12 月 1 日 V9.10：Seedream 5.0 pro 8 张（罗盘 3、字盘 3、FAST 首帧 2）¥2.4；Seedance 2.0 mini 720p FAST 4 秒，87,300 token，约 ¥2.0。合计约 ¥4.4。
- 12 月 1 日 V9.11：Seedream 5.0 pro 字盘 2 张 ¥0.6；Seedance 2.0 mini 720p 字盘、罗盘各 4 秒，约 ¥4.0。合计约 ¥4.6。
- 合计约 ¥126（不含 V9）。一共生成了 37 秒视频，片中只用了 12.2 秒。
- 更省的做法：Seedance 2.0 mini 720p（¥0.50/秒），或 2.0 1080p（¥2.48/秒）；静帧控制在 2.61M 像素以内（¥0.30/张），或用 Seedream 5.0 flash（¥0.12/张）。

## 旧稿工程

V5b：`cut_v5b.py`、`v5b.py`、`export.sh`；V5 第一稿：`cut.py`、`render.py`。
