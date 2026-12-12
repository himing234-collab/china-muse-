# 视频提示词方案（《China》复刻 · Muse 版）

- 写于 2026-12-11，Codex。**状态：方案，等用户确认；没有提交任何视频。**
- 前提：36 镜首帧样张用户已通过（含 12-11 重做的镜 1、镜 22）。
- 范围：24 个视频镜头（`cut_r1.py` 里 `kind='video'` 的行），12 个静帧不在此列。

## 一、这片子的硬约束，决定了提示词怎么写

1. **弧线是骨架。** 每镜的弧顶都要落在画高 50.5%，字幕压在这条线上。机位一动（摇、俯仰、变焦、推拉），弧顶就离开这条线。
   → 24 条视频**全部锁死机位**；提示词里把「承弧的那条边」点名写明不动。缓推之类交给后期（`v98.py` 的 `vpush`，绕弧顶推，线不动）。
2. **大多数镜头只放 0.2–0.5 秒。** 24 镜里：4.1 秒 1 镜、2.3 秒 1 镜、约 1 秒 6 镜、约 0.5 秒 14 镜、0.2 秒 2 镜（5 帧）。
   → 动作必须「第 0 帧已经在进行」，不写起手式；5 秒内匀速持续、不收尾，让剪辑能从任意一段取用。
3. **Muse 的静画面会「沸腾」。** 本工作区另一个项目（《地球online 2》补拍 54 条）的结论：只写「固定机位 + 自然运动」是画面沸腾（纹理闪烁蠕动）的根源之一；改成「时间码分段的可见动作」后 54 条运镜全部执行、几何稳定。
   → 每镜都有一层一直在动的环境（火、雾、汽、光），并按秒分段写清它在做什么，不写「自然地动」。
4. **一镜只做一件事。** 每镜一个主动作，加一层环境动；不叠第二个动作。
5. **风险点单独处理。** 汉字（镜 7、9）、手和手臂（镜 3、15、23）、细线（镜 16、22）、画面本身（镜 6、11、21）、小空间站（镜 35）：动得越少越稳；同一镜最多重做 1 次，还不过就改静帧，不无限重抽。

## 二、提示词模板（英文，每条 80–140 词）

```
Image-to-video. The first frame is exactly the reference image: same framing, same colours, same light.
Still: <承弧的那条边> stays perfectly still — same curve, same height in the frame, for the whole shot. <其它不动的> stay still.
Motion, already under way in the first frame and continuing evenly: <主动作>. <一直在动的环境层>.
0–1 s: …  1–3 s: …  3–5 s: …            （只用到 1 秒以内的镜头，第一段再细到 0–0.5 s / 0.5–1 s）
Camera: on a locked tripod, no pan, no tilt, no zoom, no dolly, no shake, one continuous take.
Real-time speed, real physics, photographic realism, keep every detail of the first frame.
No flicker, no boiling, no warping of <这一镜最容易坏的: the characters / the fingers / the cables>, no text, no watermark.
```

写法上的几条：

- 用英文。底图和首帧都是英文提示词出的，视频提示词沿用同一套词（the red paper-cut carp、the round type table…），模型对得上号；原片的 14 条视频提示词本来也是英文。本工作区 Muse Video 中英文提示词都跑通过，语言不是风险点。
- 不重述画面。画面由首帧决定，提示词只管「什么动、怎么动、什么不动」。首帧锚定句和「不动」句是防止图生视频自己改构图。
- 主体状态用正面句写死（「恰好两条手臂、两根鼓槌」「字盘上的字保持原形」），否定只留出图那条尾巴，列这一镜真会出问题的两三项。出图时的教训是 Muse 会把否定句里的名词照字面画出来。
- 事件型镜头（锣、鼓、铁花、落子、青花盘）：事件落在第 0 帧或第一拍，硬切进去就是「击在剪点上」。

### 示例 A · 镜 4 窑火（原片提示词移植 + 加固）

```
Image-to-video. The first frame is exactly the reference image: same framing, same colours, same light.
Still: the brick arch and its crown stay perfectly still, same curve, same height in the frame, for the whole shot.
Motion, already at full strength in the first frame and continuing evenly: flames roar and flicker inside the kiln's brick arch, tongues of fire licking upward, embers glowing and pulsing, a few sparks drifting up and dying out.
0–1 s: a strong tongue of flame leaps up the middle of the arch. 1–3 s: the fire rolls from side to side, the embers pulse. 3–5 s: another surge of flame, sparks drift.
Camera: on a locked tripod, no pan, no tilt, no zoom, no dolly, no shake, one continuous take.
Real-time speed, real physics, photographic realism, keep every detail of the first frame. No flicker, no boiling, no warping of the bricks, no new objects, no text, no watermark.
```

### 示例 B · 镜 22 斜拉桥（原片是代码画的光轨，新写）

```
Image-to-video. The first frame is exactly the reference image: same framing, same colours, same light.
Still: the bridge deck keeps exactly the same curve and stays at exactly the same height in the frame; the stay cables keep their number, thickness and angles.
Motion, already under way in the first frame and continuing evenly: the ribbon of light streams along the deck, the white line flowing one way and the red line the other, like headlights and tail lights in a long exposure; the small amber lamps glow and softly pulse; thin mist drifts slowly across the river below.
0–1 s: a brighter pulse of light travels along the deck from left to right. 1–5 s: the light keeps streaming at an even pace, the mist keeps drifting.
Camera: on a locked tripod, no pan, no tilt, no zoom, no dolly, no shake, one continuous take.
Real-time speed, real physics, photographic realism, keep every detail of the first frame. No flicker, no boiling, no bending or waving of the cables, no new objects, no text, no watermark.
```

### 示例 C · 镜 23 堂鼓（事件型，手臂是风险点）

```
Image-to-video. The first frame is exactly the reference image: same framing, same colours, same light.
Still: the drum and its rim keep exactly the same curve and height in the frame; the background stays still.
Motion: the two forearms are already swinging down in the first frame. The two wooden drumsticks hit the centre of the old drumhead together within the first quarter of a second; the hide ripples and a small puff of dust jumps up from the skin; the sticks bounce back up and come down again in a strong steady rhythm, about two hits a second. Exactly two arms and two sticks, the arms attached to the top edge of the frame.
Camera: on a locked tripod, no pan, no tilt, no zoom, no dolly, no shake, one continuous take.
Real-time speed, real physics, photographic realism, keep every detail of the first frame. No flicker, no boiling, no warping of the drumhead, no new objects, no text, no watermark.
```

## 三、逐镜设计（24 镜）

「时长」是成片里实占的秒数（24 fps），不是 5 秒片段的长度。「来历」：移植 = 原片本来就是视频，提示词照搬后按模板加固；新写 = 原片是代码或 Blender，按代码当时做的事重写。

| 镜 | 画面 | 时长 | 主动作（第 0 帧已在进行） | 环境层（一直在动） | 来历 | 风险 |
|---|---|---|---|---|---|---|
| 1 | 长城满月 | 2.29 s | 提灯人沿墙顶向右慢走，小步匀速，灯笼轻摆 | 谷中薄雾流动，灯笼红光明暗 | 移植 | 人很小（约 26 px），走动可能不明显 |
| 2 | 窗花锦鲤 | 1.04 s | 窗纸后的枝影轻摇，晨光慢慢变暖 | 光斑在窗纸上移 | 移植 | 红锦鲤的细剪纹蠕动；弧 = 鲤鱼背，写明平贴不动 |
| 3 | 拉坯 | 1.04 s | 转盘转、湿泥坯原地旋转；双手轻扶不动 | 泥浆的高光带绕着坯顶滑 | 移植 | 手指；手写得越安静越稳 |
| 4 | 窑火 | 1.04 s | 火舌翻卷上舔，炭火明暗 | 火星上飘后熄 | 移植 | 低 |
| 5 | 扎染布 | 1.04 s | 一道慢浪从近处掠过布面，到远边前消散 | 光泽顺着织纹滑过 | 新写 | 蝴蝶、鱼纹变形；远边（弧）不动 |
| 6 | 千里江山图 | 0.50 s | 石青石绿在绢上慢慢洇深，像画还没干 | 绢面的微光 | 新写 | Muse 重画笔触；备选静帧 |
| 7 | 活字字盘 | 0.50 s | 字盘绕轴极慢匀转，活字沿弧线滑过 | — | 移植 | 汉字变形；转得越慢越稳 |
| 8 | 黄山云海 | 0.50 s | 云海从左向右流（延时感） | 云絮沿崖壁上飘 | 移植 | 上方补出的天空里长出云或鸟 |
| 9 | 罗盘 | 0.54 s | 盘面极慢匀转，字环沿弧滑动 | 中心磁针轻颤 | 移植 | 汉字变形 |
| 11 | 画像砖驿马 | 0.54 s | 画上的马原地飞奔（2D 手绘动画感） | 鬃毛、马尾巴、骑手披风飘 | 移植 | 马腿糊；砖墙和红土带不动 |
| 14 | 铜锣 | 0.50 s | 第 0 帧刚被敲响：锣面同心细纹扩散 | 高光在锣面上发抖 | 新写 | 默认不出现木槌（见取舍 3） |
| 15 | 围棋落子 | 0.54 s | 白子从上方落下，稳稳落在三子旁的空点上 | — | 移植改 | 默认不出现手（见取舍 2） |
| 16 | 天眼 FAST | 1.00 s | 晨雾在峰间流动，云从左向右 | 馈源舱几乎不动地轻晃 | 移植 | 六塔六索这些细线 |
| 20 | 青花盘 | 1.04 s | 盘在转轮上慢转，笔尖不动，沿盘沿拉出一条湿钴线 | 釉面高光随转动滑 | 新写 | 笔尖糊、线被抹开；盘沿（弧）不动 |
| 21 | 墨 | 0.50 s | 湿光沿墨拱上缘从左到右走一遍 | 下方淡墨往下再洇一点 | 新写 | 低；墨拱上缘（弧）不动 |
| 22 | 斜拉桥 | 0.46 s | 灯带顺着桥面流：白往前、红往后 | 路灯微亮，江雾漂 | 新写 | 拉索抖、弯 |
| 23 | 堂鼓 | 0.58 s | 第 0 帧已在挥下，四分之一秒内双槌同时击中，鼓面起纹、尘土弹起，回弹再击 | — | 移植 | 手臂、鼓槌变形或多出来 |
| 24 | 油纸伞 | 0.46 s | 伞绕轴匀速慢转 | 竹骨沿弧滑动，透光 | 移植 | 伞骨糊；伞沿（弧）不动 |
| 25 | 热像紫砂壶 | 0.50 s | 热汽柱持续翻滚上升 | 壶身热度明暗呼吸 | 新写 | 低 |
| 26 | 打铁花 | 0.46 s | 第 0 帧已在爆花：万点金橙火星呈扇形冲上、抛物线下落 | — | 新写 | 低；不出现烟团 |
| 28 | 舞龙 | 0.21 s | 只有余烬上升、闪烁（龙身是弧，不动） | — | 新写 | 只用 5 帧，建议改静帧（取舍 1） |
| 32 | 小笼包 | 0.21 s | 蒸汽上升 | — | 新写 | 只用 5 帧，建议改静帧（取舍 1） |
| 35 | 天宫 | 0.46 s | 空间站极缓慢地漂移，太阳翼反光 | 地球云层极慢转 | 新写 | 空间站结构变形；备选静帧 |
| 36 | 梯田·片名 | 4.12 s | 农夫沿田埂向右慢走，走的距离短、不出画 | 倒影同步，水面涟漪，晨雾 | 移植 | 人物走出画；整段 4 秒多都要稳 |

合计：移植 13 镜（1、2、3、4、7、8、9、11、15、16、23、24、36），新写 11 镜（5、6、14、20、21、22、25、26、28、32、35）。

镜 5 的分镜说明里原来写的是「镜头极缓推进」，和锁机位冲突，写进分镜行时一并改掉。

## 四、提交顺序与验收

1. **先出 5 条试片**：镜 1、4、7、22、36。它们分别代表：小火苗人（镜 1）、强动效（镜 4）、汉字（镜 7）、细线（镜 22）、长镜头走动的人（镜 36）。
   试片量四件事：
   - 起幅是不是首帧、弧顶离 50.5% 漂了多少像素（`gen/clipcheck.py`）；
   - 帧率、帧数、有没有周期性卡顿（`ffprobe` + `analysis/cadence.py`），决定要不要走 `retime.py` / `evenspeed.py` 重排；
   - 分辨率（本机实测 Muse Video 出过 1216×672 和 1280×720，放到 1080p 要放大 1.5–1.6 倍，会比原片的 1080p 软）；
   - 锁机位有没有被听懂、有没有沸腾。
2. 试片没问题再出其余的，每批不超过 8 条：
   - 第二批 8 条（稳态、低风险）：2、3、8、16、20、21、24、25；
   - 第三批 8 条（各有一个风险点）：5、9、11、14、15、23、26、35；
   - 第四批 3 条（备选静帧的）：6、28、32，出不出看用户定。
   5 + 8 + 8 + 3 = 24。
3. 每条出来都量：`ffprobe` → `clipcheck.py`（抽帧 + 弧线漂移）→ `cadence.py` → 我抽帧看形变。合格标准：成片取用的那一段里弧顶漂移不超过 3 px、没有汉字 / 手 / 细线变形、有看得见的动。
4. 成片从片段第几帧开始用（`cut_r1.py` 的 `inp`）等量完再定。图生视频常从静止慢慢起步，如果开头 0.3 秒不动，就往后取一段，不强求第 0 帧。
5. 同一镜最多重做 1 次；还不过就改静帧（后期仍可加缓推），并告诉用户是哪一镜。

## 五、等用户定

1. 镜 28、32 各只有 5 帧（0.21 秒）：改静帧省 2 条，还是照出视频。我建议静帧。
2. 镜 15 落子：只落子（我建议），还是保留原片那只手。手要在 0.54 秒内入画、落子、离开，Muse 的手容易坏。
3. 镜 14 铜锣：只做震纹（我建议），还是加一柄入画的木槌。首帧里没有槌，新物体高速入画容易变形。
4. 镜 5 扎染布：布面轻浪 + 光泽（我建议），还是别的动法。

定下以后：把 24 条提示词写进分镜行（`videoMotionPrompt`）→ 报价（24 条或 22 条，Muse Video，5 秒，16:9，无原声）→ 用户同意 → 先提交试片。
