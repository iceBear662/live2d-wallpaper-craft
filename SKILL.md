---
name: live2d-wallpaper-craft
description: "将单张二次元/插画静图制作为高质量、零残影、零扭曲的 Live2D 无缝循环动态壁纸（1080p60 MP4 + 双击离线 WebGL HTML + Wallpaper Engine 工程）的完整实战技能。包含开工前按需求询问并推荐拆分档位（轻量 5–6 层 / 推荐精细 8–10 层 / 极致 11–14 层）、基于 Nano Banana 3（或等效高精度指令图像编辑模型）的三底板串行零 PSD 反拆法、零绿边抠图与藏缝延伸、刚柔分治无形变运动链、uv_blinks_v2 刚性睫毛眨眼、动作幅度标定以及跨平台 Playwright+FFmpeg 渲染验收全流程。当用户要求「做成 Live2D 动态壁纸/循环壁纸/给插画做动态/修动态壁纸扭曲或残影/拆分图层做动画」时立即加载。"
---

# Live2D 动态壁纸制作实战技能（live2d-wallpaper-craft）

> 面向单张成品二次元/插画静图的零 PSD Live2D 壁纸工业化流程。核心目标：**零背景残影、零橡胶扭曲、自然灵动的原画级眨眼、舒展有呼吸感的动作幅度、100% 数学无缝循环**，一次交付高清 MP4、离线双击 WebGL HTML 与 Wallpaper Engine 工程。

---

## 一、开工前先询问用户拆分档位（必给推荐选项）

拿到定稿原图后，**除非用户已在指令中明确指定层数或精细度**，否则先向用户确认本次拆分档位（优先使用交互式提问工具如 `ask_question`；若当前环境无交互表单工具，则以简洁编号选项直接提问），并将 **8–10 层精细标准档** 置于首位标注推荐：

| 档位选项 | 图层数 | AI 底板消耗（Nano Banana 3） | 典型拆分内容 | 适用场景 |
|---|---:|---:|---|---|
| **精细标准档（推荐）** | **8–10 层** | 3 次串行（`bg` + `char` + `core_body`） | 纯净背景 + 前/背景动件 + 独立头/躯干/四肢 + 独立长发/披风/尾巴/手持物/耳饰兽耳 | **95% 单人插画首选**：零残影、零扭曲、观感与配额最均衡 |
| **轻量快速档** | **5–6 层** | 2 次串行（`bg` + `char`，按需补 1 次） | 纯净背景 + 人物主体 + 1–2 个分离大附件或前景遮挡物 | 节省生图配额、快速预览、或主体姿态简单无需拆四肢 |
| **极致精拆档** | **11–14 层** | 4–5 次串行（增拆独立手臂/前景/多附件） | 在标准档上继续细拆独立双臂、多缕前发、复杂前景遮挡与多层道具 | 主视觉精修、双人构图或前景遮挡极丰富的复杂场景 |

> **向用户解释推荐理由的边界**：`≤3 层` 整人平面形变极易拉歪五官、手指与鞋跟；无原稿 PSD 时强行碎切 `>15 层`（如逐根切手指或碎切五官）容易产生黑缝与对位漂移，一般不建议。
>
> 详细拆层清单、3 底板反拆公式与 Nano Banana 3 提示词模板见 [references/layer-architecture.md](./references/layer-architecture.md)。

---

## 二、标准四步制作管线（拿到定稿图 → 确认档位 → 开始拆分）

### Step 0：确认档位与比例（若用户未指定）
1. 询问用户选择上方 3 个档位之一（默认推荐 `精细标准档 8–10 层`），并结合当前画面用一句话列出计划拆出的核心部件（如「含披风、尾巴、双腿与独立手臂」）。
2. 记录原图真实分辨率 `(W, H)` 与宽高比 `aspect = W / H`（兼容 `16:9` 横屏、`21:9` 带鱼屏、`9:16` 竖屏壁纸；输出 MP4 默认按同比例 1080p 档，如 `1920×1080`）。

### Step 1：Nano Banana 3 串行反拆底板（严禁并发！）
将原图保存为 `raw/master.jpg`，优先使用 **Nano Banana 3**（如内置 `image-generator` 或等效像素级指令图像编辑工具）**严格串行**（一次仅发起 1 个请求）生成底板——并发易触发 429 限流；若遇 429/503 配额限制，切勿盲目重试，也不要擅自向用户本机下载数百 MB 的本地分割/修复模型。

以推荐的 **8–10 层精细标准档（3 张核心底板）** 为例：
1. **`raw/bg_clean.jpg`**：完整移除人物及需要独立运动的前景遮挡物，按原画风与原透视干净补全背景。
2. **`raw/char_chroma.jpg`**：完整人物（含全部头发、披风、尾巴、手持道具）置于纯平 `#00FF00` 绿幕，保持像素级位置与细节不变。
3. **`raw/core_body_chroma.jpg`**：基于 `char_chroma` 移除**头部、长后发/飘带、披风、尾巴、手持道具**，仅留核心躯干/服装/四肢置于纯平 `#00FF00` 绿幕，并让 Nano Banana 3 自动补全被遮挡的**脖颈、领口、肩袖与裙摆**。

> **三底板反拆的核心威力**：`char_chroma - core_body_chroma` 一次即可清晰分离出「头 + 后发 + 披风 + 尾巴 + 手持物」五大部件，且 `core_body_chroma` 自带 AI 补全的干净脖颈、领口和裙摆作为藏缝底衬！

### Step 2：本地精拆 + 藏缝补齐 + 极限姿态压测（`scripts/layer_utils.py`）
复用 [scripts/layer_utils.py](./scripts/layer_utils.py)（对齐 → 零绿边抠图 → 分区剥离 → 藏缝延伸 → 去 1px 残边）：
1. **先画坐标格，再写多边形**：先用 `save_split_grid` 输出带 `100px` 网格的 `char_only(红) vs core_body(绿)` 总览图及关键接缝的 3–4× 局部放大图，绝不盲猜坐标。
2. **ECC 亚像素对齐**：`bg_clean`、`char_chroma` 对齐到 `master.jpg`；`core_body_chroma` 对齐到 `char_chroma`（掩膜避开被修改或地面遮挡区域，残差应 `< 0.3px`）。
3. **`L0_bg.png` 零残影铁律**：**直接使用对齐后的 `bg_clean` + 远景全局色彩校准**，**绝对禁止**在人物轮廓外把 `master.jpg` 贴回背景（哪怕差 2px 也会把描边与阴影永久烙在背景上形成人物残影）。
4. **重叠前景提取**：下巴、垂落颊发、耳坠往往压在 `core_body` 补全的脖颈/衣领上，不能只取 `char_a - core_a`，应取 `char_only ∪ (|char - core| > thresh)`（限定在脖颈/下巴 ROI 内）。
5. **藏缝延伸（Tuck Backing）**：所有被上层遮挡的连接根部必须向遮挡区延伸 `14–30px`：
   - 脖颈向上延 `18–26px`；大腿向裙内延 `22–28px`；披风向肩袖后延 `24–30px`；尾巴向裙后延 `24–28px`；发尾向发髻后延 `14–20px`；手持纸向指尖/拇指后延 `10–16px`。
   - 延伸前先对源掩膜**腐蚀 `2–4px`**（`erode_source_px`），绝不把邻接高对比边界（如深色手指、彩色裙边）拖色进藏缝。
6. **消灭 1px 轮廓残边**：从父层（`core_body` 或 `head`）扣除子层（如双腿、独立手臂、猫耳）时，接缝处精确切分，**非接缝的外部自由轮廓必须用膨胀（`dilate 5–7px`）掩膜彻底扣净**，防止运动后原位残留 1px 细线。
7. **进 WebGL 前强制视觉压测**：输出并实际查看（如 `read_file` 或图像查看工具）两张质检图：
   - **全图层棋盘格拼图（Contact Sheet）**：逐层查绿边、碎点、错切；
   - **极限姿态压力测试图（Stress-Test Pose）**：将头转 `±3.5°`、四肢摆 `±3.5°`、尾巴/披风甩 `±5°` 合成，确认 0 裂缝、0 残边、0 绿边后再写 Shader。

### Step 3：零扭曲 WebGL 1.0 引擎与动作编排
完整 GLSL ES 1.00 模式见 [references/webgl-shader-patterns.md](./references/webgl-shader-patterns.md)，严守四条物理规则：
1. **刚柔分治**：
   - **100% 刚性禁止非均匀形变**：背景建筑/家具/窗框/黑板/金属环、人物面部、五指、双腿/鞋跟、服装文字与徽章。
   - **等比刚性旋转**：UV 旋转必须乘除真实宽高比 `uAspect = W / H`，否则必然斜切变形。
   - **父子运动链**：`Torso → Head → (Earring / Ears / Ahoge / Back Hair)`，`Torso → Arm → Held Paper`，`Torso → Legs / Cape / Tail`。
   - **悬臂柔波**：仅对独立柔性层施加根部为 `0`、向自由端平滑增强的幂次行波。
2. **眨眼默认首选 `uv_blinks_v2`**：
   - 在独立 `L_head` 的片元着色器中直接执行分段刚性睫毛闭合（原画厚涂上睫毛块保持原样刚性下移 + 虹膜自然压缩 + 下睑微抬），配合非对称拟人曲线（`~80ms` 闭 + `~55ms` 停 + `~145ms` 睁）。
   - **避免**用人工绘制的扁平闭眼贴片做透明度淡入淡出（观感发假且易出现半透重影）。
3. **动作幅度保持舒展不保守**（参考 `references/webgl-shader-patterns.md` 标定表）：
   - 头部刚性摆动 `±2.2°–3.2°`，四肢刚性轻摆 `±2.8°–3.5°`，浮空躯干 `±12–16px`（坐姿呼吸 `±3–5px`），长发/披风/尾巴自由端 `±14–24px`，耳坠/兽耳/呆毛 `±5°–9°`。
   - 全局微超扫描 `1.024–1.028` 防止 2.5D 景深视差露出画边黑线。
4. **数学 100% 无缝循环**：默认 `12.0s`（`720 帧 @ 60fps`），所有动画、粒子、光柱、指示灯均基于归一化相位 `uPhase ∈ [0,1)` 的**整数谐波** `sin(2π·k·p + φ)`。

### Step 4：关键帧验收 + 1080p60 MP4 渲染 + 离线交付
使用跨平台渲染器 [scripts/render_wallpaper.py](./scripts/render_wallpaper.py)（自动探测 Chrome/Chromium 与 FFmpeg/FFprobe）：
1. 先跑 `--mode keyframes` 导出 `p000`、`p250_blink`、`p500_mid`、`p998_end`：
   - 数值验收：`loop_diff(0 vs 719) < 1.0`，`motion_diff(0 vs 360)` 明显可见（一般 `8–28`）；
   - 视觉验收：肉眼查看 `p250_blink`（眨眼自然度）和 `p500_mid`（峰值动作零缝零扭曲）。
2. 再跑 `--mode video`（多套壁纸可并行渲染）编码 `H.264 yuv420p`、`CRF 15`、`+faststart` MP4。
3. **终检三件套**：
   - `ffprobe` 校验分辨率、帧率 `60/1`、总帧数 `720`、时长 `12.000s`；
   - 从最终 MP4 抽 1 帧肉眼检查无编码坏帧；
   - 通过 `file://` 打开单文件 `live2d_wallpaper_standalone.html` 校验 `window.__LIVE2D_READY__ === true` 且控制台 `errors == 0`。

---

## 三、七条避坑铁律

1. **绝不在 `L0_bg` 中回贴 `master.jpg`** → 否则必出人物轮廓残影。
2. **绿幕去溢色必须覆盖窄发缝** → 种子覆盖窄缝 `eg > 44` + 全局钳制 `G <= max(R,B) + 1`（不伤青蓝高光）+ Voronoi `alpha_bleed`。
3. **WebGL 1.0 双端声明 `precision highp int;`** → VS 与 FS 共享 `uniform int` 时漏写会导致 Chrome ANGLE 链接失败。
4. **逐层复用 `TEXTURE0` 绘制** → 绝不同时绑定 10 个纹理单元，兼容所有 8-texture 限制设备。
5. **内联 SVG favicon** → 避免本地 HTTP 预览与浏览器控制台 404 报错。
6. **FFmpeg 9.x 兼容** → 涉及帧率模式参数时使用 `-fps_mode vfr` 而非已废弃的 `-vsync`。
7. **尊重配额与本地磁盘** → 优先使用 Nano Banana 3 串行三底板反拆，绝不未经同意下载大型本地 ML 模型权重。

---

## 四、配套资源索引

- 图层拆分标准、Nano Banana 3 提示词模板、藏缝/去残边规范：[references/layer-architecture.md](./references/layer-architecture.md)
- WebGL 1.0 着色器模板、`uv_blinks_v2` 源码、黄金幅度表：[references/webgl-shader-patterns.md](./references/webgl-shader-patterns.md)
- 通用 Python 抠图/对齐/藏缝/压测工具库：[scripts/layer_utils.py](./scripts/layer_utils.py)
- 跨平台 Playwright + FFmpeg 关键帧验收与 MP4 渲染器：[scripts/render_wallpaper.py](./scripts/render_wallpaper.py)
