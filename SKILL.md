---
name: live2d-wallpaper-craft
description: "将单张二次元/插画静图制作为高质量、零残影、零扭曲的 Live2D 无缝循环动态壁纸（1080p60 MP4 + 双击离线 WebGL HTML + Wallpaper Engine 工程）的完整实战技能。包含开工前按需求向用户提供推荐拆分档位（轻量 5–6 层 / 推荐精细 8–10 层 / 极致 11–14 层）、3 底板 Nano Banana 3 串行反拆法、零绿边抠图与藏缝延伸、刚柔分治无形变运动链、uv_blinks_v2 刚性睫毛眨眼、动作幅度标定以及 Playwright+FFmpeg 渲染验收全流程。当用户要求「做成 Live2D 动态壁纸/循环壁纸/给插画做动态/修动态壁纸扭曲或残影/拆分图层做动画」时立即加载。"
---

# Live2D 动态壁纸制作实战技能（live2d-wallpaper-craft）

> 沉淀自多套 1080p60 商业级二次元动态壁纸的真实迭代与排坑经验。核心目标：**零背景残影、零橡胶扭曲、自然灵动的原画级眨眼、肉眼舒展的动作幅度、100% 数学无缝循环**。

---

## 一、开工前先问用户拆分档位（必给推荐选项）

拿到定稿原图后，**除非用户已在指令中明确指定层数或精细度**，否则先用 `ask_question` 向用户确认本次的拆分档位（把 **8–10 层精细档** 放在首位并标注推荐），避免配额浪费或精度不符预期：

| 档位选项 | 图层数 | AI 底板消耗 | 典型拆分内容 | 适用场景 |
|---|---|---|---|---|
| **精细标准档（推荐）** | **8–10 层** | 3 次串行（`bg` + `char` + `core_body`） | 纯净背景 + 前/背景动件 + 独立头/躯干/四肢 + 独立长发/披风/尾巴/手持物/耳饰兽耳 | **95% 单人插画首选**：零背景残影、零扭曲、性价比与观感最优 |
| **轻量快速档** | **5–6 层** | 2 次串行（`bg` + `char`，或按需补 1 次） | 纯净背景 + 人物主体 + 1–2 个分离大附件（如尾巴/披风/前景物） | 节省生图配额、快速预览、或主体姿态简单无需拆四肢的场景 |
| **极致精拆档** | **11–14 层** | 4–5 次串行（按需增拆独立手臂/前景/多附件） | 在标准档基础上进一步拆出独立双臂、多缕前发、复杂前景遮挡与多层道具 | 主视觉精修、双人构图、或画面前景遮挡与大道具非常丰富的构图 |

> **避坑提示（给用户的建议依据）**：`≤3` 层整人平面形变极易产生面部/手指/鞋跟橡胶扭曲；无原始 PSD 时强行拆 `>15` 层（如逐根切手指/五官）容易产生黑缝与对位灾难，一般不建议。
>
> 详细拆层清单、3 底板反拆公式与 Nano Banana 3 提示词模板见 [references/layer-architecture.md](./references/layer-architecture.md)。

---

## 二、标准四步制作管线（拿到定稿图 → 确认档位 → 开始拆分）

### Step 0：确认档位（若用户未指定）
用 `ask_question` 给出上面 3 个档位选项（默认首位 `(Recommended) 精细标准档（8–10 层，推荐）`），并根据原图构图顺带一句话说明建议拆分出的关键部件（如「含披风、猫尾、双腿与独立左臂」）。用户选定后再进入 Step 1。

### Step 1：按选定档位串行生成 AI 底板（严禁并发！严禁私自下本地模型！）
拿到原图保存为 `raw/master.jpg` 后，按所选档位**严格串行**调用 `image-generator`（并发会立即触发 429 限流；遇到配额 429/503 绝不盲目重试）。以推荐的 **8–10 层精细标准档（3 底板）** 为例：
1. **`raw/bg_clean.jpg`**：完整移除人物及需要独立运动的前景遮挡物，干净补全背景。
2. **`raw/char_chroma.jpg`**：完整人物（含全部头发、披风、尾巴、手持物）置于纯平 `#00FF00` 绿幕，保持像素级位置不变。
3. **`raw/core_body_chroma.jpg`**：在 `char_chroma` 基础上移除**头部、长后发/飘带、披风、尾巴、手持纸张/道具**，仅留核心躯干/服装/四肢置于 `#00FF00` 绿幕，并让模型自动补全被遮挡的**脖颈、领口、裙摆与肩背**。

> **为什么这 3 张底板是神器？**
> `char_chroma` 减 `core_body_chroma` 一次就能自然分离出「头 + 后发 + 披风 + 尾巴 + 手持物」五大部件，且 `core_body_chroma` 已经自带 AI 画好的完美脖颈、领口和裙摆补全！

### Step 2：本地精确分层 + 藏缝补齐 + 姿态压测（`scripts/layer_utils.py`）
使用 [scripts/layer_utils.py](./scripts/layer_utils.py) 提供的标准化函数完成提取（对齐 → 零绿边抠图 → 区域分离 → 藏缝延伸 → 1px 残边清除）：
1. **ECC 亚像素对齐**：把 `bg_clean`、`char_chroma` 对齐到 `master.jpg`；`core_body_chroma` 对齐到 `char_chroma`（避开底部遮挡区和被修改的局部手势，残差应 `< 0.3px`）。
2. **`L0_bg.png` 零残影铁律**：**直接使用对齐后的 `bg_clean` + 远景全局色彩校准**，**绝对禁止**在人物轮廓外把 `master.jpg` 回贴到背景上（哪怕差 2px 也会把描边和阴影永久印在黑板/墙面上形成人物残影！）。
3. **重叠前景提取**：头部下巴、垂落颊发、耳坠往往覆盖在 `core_body` 补全的脖颈/衣领上，不能只取 `char_a - core_a`，应取 `char_only ∪ (|char - core| > thresh)`（限定在脖颈/下巴 ROI 内）。
4. **藏缝延伸（Tuck Backing）**：所有被上层遮挡的连接端必须向遮挡区延伸 `14–30px`：
   - 躯干脖颈向上延 `18–26px`（防抬头露缝）；
   - 大腿向裙摆内延 `22–28px`；披风向肩袖后延 `24–30px`；尾巴向裙后延 `24–28px`；发尾向发髻后延 `14–20px`；手持纸向指尖/拇指后延 `10–16px`。
   - **关键**：延伸前先对源掩膜**腐蚀 `2–4px`**（`erode_source_px`），绝不把邻接部件的异色描边（如紫色裙边、黑色指缝）拖进藏缝！
5. **消除 1px 轮廓残边**：从父层（`core_body` 或 `head`）扣掉子层（如双腿、独立手臂、猫耳）时，在**远离接缝的自由轮廓区必须用膨胀（`dilate 5–7px`）掩膜彻底扣净**，绝不能用腐蚀掩膜扣，否则运动后原位会留下一圈 1px 细线。
6. **强制视觉压测**：写 Shader 前必须先输出并 `read_file` 检查两张图：
   - **全图层棋盘格拼图（Contact Sheet）**：逐层排查绿边、碎点、错切；
   - **极限姿态压力测试图（Stress-Test Pose）**：把头转 `±3.5°`、四肢摆 `±3.5°`、尾巴/披风甩 `±5°` 合成，确认 0 裂缝、0 残边、0 绿边！

### Step 3：零扭曲 WebGL 1.0 引擎与动作编排
完整 GLSL ES 1.00 模板见 [references/webgl-shader-patterns.md](./references/webgl-shader-patterns.md)。必须严格遵守四条物理铁律：
1. **刚柔分治**：
   - **100% 刚性禁止非均匀形变**：背景建筑/窗框/课桌/黑板/金属星环、人物面部、五指、双腿/鞋跟、服装文字/徽章。
   - **等比刚性旋转**：UV 旋转必须乘除 `uAspect`（`16/9`），否则产生斜切扭曲。
   - **父子联动链**：`Torso → Head → (Earring / Ears / Ahoge / Back Hair)`，`Torso → Arm → Held Paper`，`Torso → Legs / Cape / Tail`。
   - **悬臂柔波**：仅对独立柔性层施加根部锚定（`distFromRoot == 0` 处位移为 `0`）的平滑幂次行波。
2. **眨眼首选 `uv_blinks_v2`**：
   - 在独立 `L_head` 的片元着色器中直接对眼部局部坐标系执行分段刚性睫毛闭合（原画上睫毛块保持原样刚性下移 + 虹膜自然压缩 + 下睑微抬），搭配非对称拟人曲线（`~80ms` 闭 + `~55ms` 停 + `~145ms` 睁）。
   - **不要**用人工绘制的扁平矢量闭眼贴片做透明度淡入淡出（观感发假且有重影）。
3. **动作幅度不要过保守**（参考实测黄金幅度，见 `references/webgl-shader-patterns.md`）：
   - 头部刚性摆动 `±2.2°–3.2°`，四肢刚性轻摆 `±2.8°–3.5°`，浮空躯干 `±12–16px`（坐姿呼吸 `±3–5px`），长发/披风/尾巴自由端 `±14–24px`，耳坠/兽耳/呆毛 `±5°–9°`。
   - 全局微超扫描 `1.024–1.028` 防止 2.5D 景深视差露出画边黑线。
4. **数学 100% 无缝循环**：固定 `12.0s`（`720 帧 @ 60fps`），所有动画/粒子/光柱/LED 均使用相位 `uPhase ∈ [0,1)` 的**整数谐波** `sin(2π·k·p + φ)`。

### Step 4：关键帧验收 + 并行渲染 1080p60 MP4 + 离线交付
使用 [scripts/render_wallpaper.py](./scripts/render_wallpaper.py) 驱动无头 Chrome（ANGLE Metal）与 FFmpeg：
1. 先跑 `--mode keyframes` 导出 `p000`、`p250_blink`、`p500_mid`、`p998_end`，同时满足：
   - 数值验收：`loop_diff(0 vs 719) < 1.0`，`motion_diff(0 vs 360)` 达到明显可见幅度（一般 `8–28`）；
   - 视觉验收：用 `read_file` 肉眼检视 `p250_blink`（眨眼自然度）和 `p500_mid`（峰值动作零缝零扭曲）。
2. 再跑 `--mode video`（多张壁纸可并行启动多个独立任务）导出 `1920×1080 @ 60fps`、`H.264 yuv420p`、`CRF 15`、`+faststart` 的 MP4。
3. **终检三件套**：
   - `ffprobe` 校验分辨率 `1920×1080`、帧率 `60/1`、总帧数 `720`、时长 `12.000s`；
   - `ffmpeg` 从最终 MP4 抽 1 帧用 `read_file` 肉眼确认编码无坏帧；
   - 用 Playwright 以 `file://` 直接打开 `live2d_wallpaper_standalone.html` 校验 `window.__LIVE2D_READY__ === true` 且控制台 `errors == 0`。

---

## 三、七条血泪避坑铁律

1. **绝不在 `L0_bg` 中回贴 `master.jpg`** → 否则必出人物轮廓残影。
2. **绿幕去溢色必须覆盖窄发缝** → 不能只抠 `eg > 80`，需种子覆盖窄缝 `eg > 44` + 全局钳制 `G <= max(R,B) + 1`（安全不伤青蓝高光）+ Voronoi `alpha_bleed`。
3. **WebGL 1.0 双端声明 `precision highp int;`** → VS 与 FS 共享 `uniform int uLayerId` 时漏写会导致 Chrome ANGLE Metal 链接直接失败。
4. **逐层复用 `TEXTURE0` 绘制** → 绝不同时绑定 10 个采样器，确保 100% 兼容所有 8-texture 限制设备。
5. **内联 SVG favicon** → 杜绝本地 HTTP 服务和浏览器控制台 404 报错。
6. **FFmpeg 9.x 兼容** → 如需变帧率参数使用 `-fps_mode vfr` 而非已废弃的 `-vsync`。
7. **尊重用户资产约束** → 优先使用 Nano Banana 3 串行拆层，绝不擅自向本机下载数百 MB 的外部 ONNX/分割权重。

---

## 四、配套资源索引

- 图层拆分标准、Nano Banana 3 提示词模板、藏缝/去残边细节：[references/layer-architecture.md](./references/layer-architecture.md)
- WebGL 1.0 完整 Shader 模式、`uv_blinks_v2` 源码、黄金幅度表：[references/webgl-shader-patterns.md](./references/webgl-shader-patterns.md)
- 通用 Python 抠图/对齐/藏缝/压测工具库：[scripts/layer_utils.py](./scripts/layer_utils.py)
- 通用 Playwright + FFmpeg 关键帧验收与 1080p60 MP4 渲染器：[scripts/render_wallpaper.py](./scripts/render_wallpaper.py)
